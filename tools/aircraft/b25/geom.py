"""B-25J-10-NC 43-35972 "Maid in the Shade": registries, helpers, wing and tail; build() calls the rest.

Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the tip of the nose glazing, Z = 0 on the propeller shafts, X = 0 on the centreline.
    A station s (metres aft of the datum) is y = -s.
build.py later moves everything to the centre of mass. The measurements are in plan_data.py; the
fuselage is in geom_body.py, engines and undercarriage in geom_power.py, the crew stations in
cockpit.py and cabin.py.
"""

import math

import plan_data as P
from lib import meshkit as mk
from lib.meshkit import Mesh, interp, lerp, merge

AIRCRAFT_ID = "b25"
AIRCRAFT_NAME = 'North American B-25J Mitchell 43-35972 "Maid in the Shade"'
SCHEMA = 1
IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
HINGE_GAP = 0.008
HALF = P.SPAN / 2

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
# Wing: NACA 23017 at the root, 4409R at the tip, gull centre section
# ----------------------------------------------------------------------------------------------
def _yt(c):
    """NACA four- and five-digit half thickness for unit thickness; closed trailing edge."""
    c = min(max(c, 0.0), 1.0)
    return 5 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3 - 0.1036 * c ** 4)


def _camber_230(c):
    m, k = 0.2025, 15.957
    if c < m:
        return k / 6 * (c ** 3 - 3 * m * c * c + m * m * (3 - m) * c)
    return k * m ** 3 / 6 * (1 - c)


def _camber_44r(c):
    """4 % camber at 40 % chord, reflexed at the rear ("R"; its amount is assumed)."""
    z = 0.04 / 0.16 * (0.8 * c - c * c) if c < 0.4 else 0.04 / 0.36 * (0.2 + 0.8 * c - c * c)
    return z - 0.012 * c * c * math.sin(math.pi * c)


def _tip_u(x):
    return min(max(abs(x) - P.TIP_X0, 0.0) / (HALF - P.TIP_X0), 1.0)


def wing_le_te(x):
    ax = abs(x)
    chord = P.ROOT_CHORD + (P.TIP_CHORD - P.ROOT_CHORD) * ax / HALF
    le = P.WING_S0 + P.TAN_SWEEP * ax
    u = _tip_u(x)
    if u > 0:  # the tip cap: a rounded outline about a line a little ahead of mid chord
        mid = le + 0.45 * chord
        k = (1 - u ** 2.4) ** (1 / 2.4)
        le, chord = mid - 0.45 * chord * k, chord * k
    return le, le + chord


def wing_le(x):
    return wing_le_te(x)[0]


def wing_te(x):
    return wing_le_te(x)[1]


def wing_tc(x):
    """Thickness over chord; the thickness itself tapers linearly."""
    f = min(abs(x), HALF) / HALF
    t = lerp(P.TC_ROOT * P.ROOT_CHORD, P.TC_TIP * P.TIP_CHORD, f)
    return t / lerp(P.ROOT_CHORD, P.TIP_CHORD, f)


def wing_twist(x):
    return lerp(P.INC_ROOT, P.INC_TIP, min(abs(x), HALF) / HALF)


def wing_z0(x):
    """Height of the leading edge."""
    ax = abs(x)
    return (P.WING_Z0 + min(ax, P.JOINT_X) * math.tan(math.radians(P.DIH_IN))
            + max(ax - P.JOINT_X, 0.0) * math.tan(math.radians(P.DIH_OUT)))


def wing_pt(x, c, upper, dz=0.0):
    """Point of the wing at span x, chord fraction c (0 = leading edge), upper or lower surface."""
    le, te = wing_le_te(x)
    chord = te - le
    full = P.ROOT_CHORD + (P.TIP_CHORD - P.ROOT_CHORD) * abs(x) / HALF
    f = min(abs(x), HALF) / HALF
    k = math.sqrt(max(1.0 - _tip_u(x) ** 2, 0.0))
    t = wing_tc(x) * _yt(c) * full * k
    zc = lerp(_camber_230(c), _camber_44r(c), f) * full * k + (t if upper else -t)
    a = math.radians(wing_twist(x))
    le0 = P.WING_S0 + P.TAN_SWEEP * abs(x)
    ds = le - le0 + c * chord  # behind the straight leading edge, about which the section is set
    return (x, -(le0 + ds * math.cos(a) + zc * math.sin(a)), wing_z0(x) + zc * math.cos(a) - ds * math.sin(a) + dz)


def wing_surface_z(x, s, upper, dz=0.0):
    le, te = wing_le_te(x)
    return wing_pt(x, min(max((s - le) / (te - le), 0.0), 1.0), upper, dz)[2]


def chord_line_z(x, s):
    return (wing_surface_z(x, s, True) + wing_surface_z(x, s, False)) / 2


N_AF = 28


def _cs(c0, c1, n=N_AF):
    return [c0 + (c1 - c0) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]


def section_ring(pt, x, c0, c1, n=N_AF, nose=0.0):
    """Closed section between two chord fractions; nose > 0 rounds the front of a control surface."""
    cs = _cs(c0, c1, n)
    ring = [pt(x, c, True) for c in cs] + [pt(x, c, False) for c in reversed(cs)]
    a, b = ring[-1], ring[0]
    for k in range(1, 5):  # from the lower front corner round to the upper one
        t = math.pi * k / 5
        p = mk.vlerp(a, b, (1 - math.cos(t)) / 2)
        ring.append((p[0], p[1] + nose * mk.vlen(mk.vsub(b, a)) * math.sin(t), p[2]))
    return ring


def _line_s(line, x):
    (x0, s0), (x1, s1) = line
    return s0 + (s1 - s0) * (abs(x) - x0) / (x1 - x0)


def _c_at(x, s):
    le, te = wing_le_te(x)
    return (s - le) / (te - le)


def skin_mat(c, n):
    return "Mat_Skin"


def _lofted(rings, start=True, end=True):
    m = mk.weld(mk.loft(rings, "Mat_Skin", cap_start=start, cap_end=end))
    m.smooth_angle, m.uv_axis = 40.0, 2
    return m


def _hinge_at(x, line, up):
    """Hinge point at span x: up = 0 on the mean line, below it as a part of the thickness."""
    c = _c_at(x, _line_s(line, x))
    a, b = wing_pt(x, c, True), wing_pt(x, c, False)
    return (x, a[1], lerp((a[2] + b[2]) / 2, b[2], -up))


def build_wing():
    g = HINGE_GAP
    fi, fo, al = P.FLAP_IN_X, P.FLAP_OUT_X, P.AILERON_X
    spans = [(0.62, fi[0], None), (fi[0], fi[1], P.FLAP_HINGE), (fi[1], fo[0], None),
             (fo[0], fo[1], P.FLAP_HINGE), (al[0], al[1], P.AILERON_HINGE)]
    rings = []
    for x0, x1, line in spans:
        xs = stations(x0 + g / 2, x1 - g / 2, 0.30)
        if x0 < P.JOINT_X < x1:
            xs = sorted(xs + [P.JOINT_X - 0.02, P.JOINT_X + 0.02])
        rings += [section_ring(wing_pt, x, 0.0, 1.0 if line is None else _c_at(x, _line_s(line, x)) - g / 2) for x in xs]
    tip = [P.TIP_X0 + (HALF - P.TIP_X0) * math.sin(math.radians(a)) for a in (0, 10, 20, 30, 40, 49, 58, 66, 73, 79, 84, 87.5, 90)]
    rings += [section_ring(wing_pt, x, 0.0, 1.0) for x in tip]
    w = _lofted(rings, end=False)
    both(lambda side, sx: static(f"Wing_{side}", "Exterior", sided(w, sx)))

    aft = (0.0, -1.0, 0.0)

    def surface(name, kind, x0, x1, line, c1, up, lo, hi, nose, tab=None):
        """A control behind `line` from x0 to x1; tab = (x0, x1) leaves room for its trim tab."""
        xs = stations(x0 + g / 2, x1 - g / 2, 0.22)
        if tab:
            xs = sorted([x for x in xs if min(abs(x - t) for t in tab) > 0.03]
                        + [t + d * g / 2 for t in tab for d in (-1, 1)])

        def end(x):
            return P_TAB(x) - g / 2 if tab and tab[0] < x < tab[1] else c1

        m = _lofted([section_ring(wing_pt, x, _c_at(x, _line_s(line, x)) + g / 2, end(x), 18, nose) for x in xs])
        ha, hb = _hinge_at(x0, line, up), _hinge_at(x1, line, up)

        def make(side, sx):
            a, b = ((sx * h[0], h[1], h[2]) for h in (ha, hb))
            d = mk.vsub(b, a) if sx > 0 else mk.vsub(a, b)
            n = f"{name}_{side}"
            pivot(n, "Exterior", a, sided(m, sx), hinge_axes=hinge_frame(d, aft))
            CONTROLS.append(dict(node=n, kind=kind, surface=f"Wing_{side}", positive="trailing_edge_down",
                                 min_deg=lo, max_deg=hi, hinge=(a, b),
                                 command_sign=-1.0 if kind == "aileron" and sx < 0 else 1.0))
        both(make)

    def P_TAB(x):
        return 1.0 - 0.115 / (wing_te(x) - wing_le(x))

    surface("Flap_Inner", "flap", fi[0], fi[1], P.FLAP_HINGE, 1.0, -1.15, 0.0, 45.0, 0.5)
    surface("Flap_Outer", "flap", fo[0], fo[1], P.FLAP_HINGE, 1.0, -1.15, 0.0, 45.0, 0.5)
    surface("Aileron", "aileron", al[0], al[1], P.AILERON_HINGE, 1.0, 0.0, -28.0, 14.0, 0.35, P.AILERON_TAB_X)
    tx = P.AILERON_TAB_X
    tm = _lofted([section_ring(wing_pt, x, P_TAB(x) + g / 2, 1.0, 6, 0.3) for x in stations(tx[0] + g / 2, tx[1] - g / 2, 0.3)])

    def tab(side, sx):
        pts = []
        for x in tx:
            p, q = wing_pt(x, P_TAB(x), True), wing_pt(x, P_TAB(x), False)
            pts.append((sx * x, p[1], (p[2] + q[2]) / 2))
        a, b = pts
        d = mk.vsub(b, a) if sx > 0 else mk.vsub(a, b)
        n = f"Trim_Aileron_{side}"
        pivot(n, f"Aileron_{side}", a, sided(tm, sx), hinge_axes=hinge_frame(d, aft))
        CONTROLS.append(dict(node=n, kind="aileron_tab", surface=f"Wing_{side}", positive="trailing_edge_down",
                             min_deg=-15.0, max_deg=15.0, hinge=(a, b), command_sign=sx))
    both(tab)
    _wing_details()


def _wing_details():
    """Oil-cooler intakes and outlets, landing light, pitot head, lights, the flap hinge brackets."""
    P_ = []
    for x0, x1 in ((3.95, 4.55),):  # slot in the leading edge outboard of the nacelle [plan, photo]
        mid = wing_pt((x0 + x1) / 2, 0.0, True)
        w = (x1 - x0) / 2
        ring = [(mid[0] + w * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), 0.055 * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)))
                for a in (2 * math.pi * k / 24 for k in range(24))]

        def at(px, dz, d):
            y = wing_pt(px, 0.004, True)[1]
            return (px, y + d, wing_z0(px) - 0.02 + dz)
        P_.append(mk.loft([[at(px, dz * 1.35, -0.035) for px, dz in ring], [at(px, dz * 1.12, 0.022) for px, dz in ring],
                           [at(px, dz, 0.026) for px, dz in ring], [at(px, dz * 0.9, -0.03) for px, dz in ring]], "Mat_Alu_Trim"))
        P_.append(mk.Mesh("Mat_Black"))
        P_[-1].v = [at(px, dz * 0.92, 0.004) for px, dz in ring]
        P_[-1].face(range(24))
    for x in (4.05, 4.40):  # outlets of the oil coolers above the wing [plan]
        fn = lambda i, j, x=x: _louvre(x, i, j)
        P_.append(mk.sheet(fn, 6, 8, "Mat_Alu_Trim"))
    det = merge(P_)
    det.smooth_angle = 40.0
    both(lambda side, sx: static(f"Oil_Cooler_{side}", "Exterior", sided(det, sx), keep_normals=False))
    lx = 5.85  # landing light behind a curved pane in the leading edge [plan]
    y = wing_pt(lx, 0.0, True)[1]
    z = wing_z0(lx)
    lamp = merge([mk.lathe([(0.105, 0.012), (0.105, 0.020), (1e-4, 0.052)], (lx, y - 0.012, z), (0, 1, 0), 20, "Mat_Glass"),
                  mk.lathe([(0.112, 0.004), (0.118, 0.018), (0.104, 0.022)], (lx, y - 0.012, z), (0, 1, 0), 20, "Mat_Alu_Trim"),
                  mk.disc((lx, y + 0.006, z), (0, 1, 0), 0.10, 20, "Mat_Lamp_White")])
    both(lambda side, sx: static(f"Landing_Light_{side}", "Exterior", sided(lamp, sx)))
    MUST["landing_light"] = (lx, y + 0.03, z)
    px = 7.5  # pitot boom, starboard [plan]
    root = wing_pt(px, 0.05, False)
    tipp = (px, wing_pt(px, 0.0, True)[1] + 0.80, root[2] - 0.05)
    static("Pitot_Boom", "Exterior", merge([
        mk.tube((px, root[1] - 0.05, root[2] + 0.02), mk.vadd(tipp, (0, -0.22, 0)), 0.021, 12, "Mat_Alu_Trim"),
        mk.tube(mk.vadd(tipp, (0, -0.22, 0)), tipp, 0.013, 12, "Mat_Steel")]))
    MUST["pitot"] = tipp

    def lights(side, sx):
        p = wing_pt(sx * (HALF - 0.10), 0.42, True)
        static(f"Nav_Light_{side}", "Exterior", mk.sphere((p[0], p[1], p[2] - 0.004), 0.035, 12, 8,
                                                          "Mat_Lamp_Green" if sx > 0 else "Mat_Lamp_Red", (1.0, 1.7, 0.7)))
    both(lights)


def _louvre(x, i, j):
    s = lerp(6.95, 7.33, j)
    px = x + 0.13 * (2 * i - 1) * (0.35 + 0.65 * j)
    rise = 0.075 * math.sin(math.pi * i) ** 0.7 * j
    return (px, -s, wing_surface_z(px, s, True, 0.002 + rise))


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def stab_le(x):
    (x0, s0), (x1, s1) = P.STAB_LE
    return s0 + (s1 - s0) * (abs(x) - x0) / (x1 - x0)


def stab_te(x):
    """Trailing edge of the elevator with its slanted ends (room for the fuselage and the rudder)."""
    ax = abs(x)
    if ax > 2.635:
        return lerp(P.STAB_TE, 15.215, min((ax - 2.635) / 0.545, 1.0))
    return lerp(15.75, P.STAB_TE, min(max(ax - 0.5, 0.0) / 0.13, 1.0))


def stab_pt(x, c, upper):
    """c runs 0..1 to the hinge line and 1..2 behind it, over the local chords."""
    le, te, h = stab_le(x), P.STAB_TE, P.STAB_HINGE
    if c <= 1.0:
        s = le + c * (h - le)
        f = (s - le) / (te - le)
    else:
        s = h + (c - 1.0) * (stab_te(x) - h)
        f = lerp((h - le) / (te - le), 1.0, c - 1.0)
    t = P.STAB_TC * _yt(f) * (te - le)
    return (x, -s, P.STAB_Z + (t if upper else -t))


_FIN_LE = [(z, s) for s, z in P.FIN_LE]
_FIN_TE = [(z, s) for s, z in P.FIN_TE]
FIN_ZMIN, FIN_ZMAX = _FIN_LE[0][0], _FIN_LE[-1][0]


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
    return mono


_FIN_LE_D, _FIN_TE_D = _dense(_FIN_LE), _dense(_FIN_TE)


def fin_le(z):
    return interp(z, _FIN_LE_D)


def fin_te(z):
    return interp(z, _FIN_TE_D)


def fin_pt(z, c, outer):
    """Fin section at height z; its centre plane is x = FIN_X."""
    le, te = fin_le(z), fin_te(z)
    t = P.FIN_T / 1.845 * _yt(c) * (te - le)
    return (P.FIN_X + (t if outer else -t), -(le + c * (te - le)), z)


def fin_x_surface(s, z):
    le, te = fin_le(z), fin_te(z)
    return fin_pt(z, min(max((s - le) / max(te - le, 1e-6), 0.0), 1.0), True)[0]


def _cf(z, s):
    return (s - fin_le(z)) / (fin_te(z) - fin_le(z))


def fin_mat(c, n):
    return "Mat_Blue" if abs(c[0]) > P.FIN_X else "Mat_Skin"


def build_tail():
    g = HINGE_GAP
    e0, e1 = P.ELEV_X
    xs = [0.0, 0.25, e0] + stations(e0, P.FIN_X, 0.28)[1:]
    st = _lofted([section_ring(stab_pt, x, 0.0, 1.0 - g, 22) for x in xs])
    both(lambda side, sx: static(f"Stab_H_{side}", "Exterior", sided(st, sx)))
    tb = P.ELEV_TAB_X

    def ct(x):
        return 2.0 - P.ELEV_TAB_C / (stab_te(x) - P.STAB_HINGE)

    ex = sorted([x for x in stations(e0 + g, e1 - g, 0.2) + [0.63, 2.635] if min(abs(x - t) for t in tb) > 0.03]
                + [t + d * g / 2 for t in tb for d in (-1, 1)])
    em = _lofted([section_ring(stab_pt, x, 1.0 + g, ct(x) - g if tb[0] < x < tb[1] else 2.0, 14, 0.4) for x in ex])
    tm = _lofted([section_ring(stab_pt, x, ct(x) + g, 2.0, 6, 0.3) for x in stations(tb[0] + g / 2, tb[1] - g / 2, 0.25)])

    def elevator(side, sx):
        a, b = (sx * e0, -P.STAB_HINGE, P.STAB_Z), (sx * e1, -P.STAB_HINGE, P.STAB_Z)
        fr = hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0))
        pivot(f"Elevator_{side}", "Exterior", a, sided(em, sx), hinge_axes=fr)
        CONTROLS.append(dict(node=f"Elevator_{side}", kind="elevator", surface=f"Stab_H_{side}", positive="trailing_edge_down",
                             min_deg=-25.0, max_deg=10.0, hinge=(a, b), command_sign=1.0))
        hs = P.STAB_TE - P.ELEV_TAB_C
        a, b = (sx * tb[0], -hs, P.STAB_Z), (sx * tb[1], -hs, P.STAB_Z)
        pivot(f"Trim_Elevator_{side}", f"Elevator_{side}", a, sided(tm, sx), hinge_axes=fr)
        CONTROLS.append(dict(node=f"Trim_Elevator_{side}", kind="trim_tab", surface=f"Stab_H_{side}", positive="trailing_edge_down",
                             min_deg=-15.0, max_deg=15.0, hinge=(a, b), command_sign=1.0))
    both(elevator)

    z0, z1 = P.RUD_Z
    cosz = [FIN_ZMIN + (FIN_ZMAX - FIN_ZMIN) * (1 - math.cos(math.pi * k / 44)) / 2 for k in range(45)]
    zs = [z for z in cosz if z < z0 - g] + [z0 - g] + stations(z0 + g, z1 - g, 0.13) + [z1 + g] + [z for z in cosz if z > z1 + g]
    n = 22

    def fin_ring(z):
        return section_ring(fin_pt, z, 0.0, _cf(z, P.RUD_HINGE - g) if z0 < z < z1 else 1.0, n)
    fm = paint(mk.weld(mk.loft([fin_ring(z) for z in zs], "Mat_Skin")), fin_mat)
    fm.smooth_angle, fm.uv_axis = 40.0, 0
    ts, tz0, tz1 = P.RUD_TAB
    rz = sorted([z for z in stations(z0 + g, z1 - g, 0.11) if min(abs(z - t) for t in (tz0, tz1)) > 0.03]
                + [t + d * g / 2 for t in (tz0, tz1) for d in (-1, 1)])
    rm = paint(mk.weld(mk.loft([section_ring(fin_pt, z, _cf(z, P.RUD_HINGE + g), _cf(z, ts - g / 2) if tz0 < z < tz1 else 1.0, 14, 0.4)
                                for z in rz], "Mat_Skin", cap_start=True, cap_end=True)), fin_mat)
    rt = paint(mk.weld(mk.loft([section_ring(fin_pt, z, _cf(z, ts + g / 2), 1.0, 6, 0.3) for z in stations(tz0 + g / 2, tz1 - g / 2, 0.2)],
                               "Mat_Skin", cap_start=True, cap_end=True)), fin_mat)
    for m in (rm, rt):
        m.smooth_angle, m.uv_axis = 40.0, 0

    def fin(side, sx):
        static(f"Stab_V_{side}", "Exterior", sided(fm, sx))
        fr = hinge_frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0))
        x = sx * P.FIN_X
        pivot(f"Rudder_{side}", "Exterior", (x, -P.RUD_HINGE, (z0 + z1) / 2), sided(rm, sx), hinge_axes=fr)
        CONTROLS.append(dict(node=f"Rudder_{side}", kind="rudder", surface=f"Stab_V_{side}", positive="trailing_edge_left",
                             min_deg=-20.0, max_deg=20.0, hinge=((x, -P.RUD_HINGE, z1), (x, -P.RUD_HINGE, z0)), command_sign=1.0))
        pivot(f"Trim_Rudder_{side}", f"Rudder_{side}", (x, -ts, (tz0 + tz1) / 2), sided(rt, sx), hinge_axes=fr)
        CONTROLS.append(dict(node=f"Trim_Rudder_{side}", kind="rudder_tab", surface=f"Stab_V_{side}", positive="trailing_edge_left",
                             min_deg=-15.0, max_deg=15.0, hinge=((x, -ts, tz1), (x, -ts, tz0)), command_sign=1.0))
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


def build_markings():
    uv = MUST["uv"]
    off = 0.003

    def fin_sheet(s0, s1, z0, z1):  # seen from starboard the nose is on the right
        return lambda i, j: (fin_x_surface(lerp(s1, s0, i), lerp(z0, z1, j)) + off, -lerp(s1, s0, i), lerp(z0, z1, j))

    h, d = P.RUD_HINGE, 0.03
    z18, zser = (1.12, 2.08), (0.70, 1.04)
    # port: reads from the nose to the tail, 1 on the fin; starboard: from the tail, 1 on the rudder
    front, rear = (h - 0.70, h - d), (h + d, h + 0.72)
    def number(side, sx):
        for tag, keys in (("Number", ("one", "eight")), ("Serial", ("s335", "s972"))):
            z = z18 if tag == "Number" else zser
            # the leading edge of the fin slopes back: the tall figures are narrower than the serial to stay on it
            fr, re = ((h - 0.57, h - d), (h + d, h + 0.60)) if tag == "Number" else (front, rear)
            first, second = (fr, re) if sx < 0 else (re, fr)
            for key, (a, b) in zip(keys, (first, second)):
                on_fin = a < h
                r = uv[key] if sx > 0 else flip(uv[key])
                decal(f"{'Stab_V' if on_fin else 'Rudder'}_{side}_{tag}_Markings", "Exterior" if on_fin else f"Rudder_{side}",
                      fin_sheet(a, b, *z), r, 16, 12, sx < 0, not on_fin)
    both(number)

    # star and bar: port upper and starboard lower wing
    cx, cs, hw = 7.35, 6.30, 1.42
    def star(upper):
        def fn(i, j):
            x = lerp(cx - hw, cx + hw, i if upper else 1 - i)
            s = lerp(cs + hw / 1.92, cs - hw / 1.92, j)
            return (x, -s, wing_surface_z(x, s, upper, off if upper else -off))
        return fn
    decal("Wing_L_Markings", "Exterior", star(True), flip(uv["star"]), 16, 12, True)
    decal("Wing_R_Markings", "Exterior", star(False), uv["star"], 16, 12)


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
    import geom_body as GB

    eye = MUST["eye_pilot"]
    point("Pt_Eye", eye)
    point("Pt_Eye_Copilot", (-eye[0], eye[1], eye[2]))
    for k in ("bombardier", "turret", "waist", "tail"):
        point(f"Pt_Eye_{k.capitalize()}", MUST[f"eye_{k}"])
    point("Pt_Head_Pivot", (eye[0], eye[1] - 0.09, eye[2] - 0.10))
    point("Pt_Pitot", MUST["pitot"])
    point("Pt_Landing_Light", MUST["landing_light"])
    point("Pt_Cam_Chase", (0.0, -34.0, 5.5))
    point("Pt_Cam_Tail", (0.0, -18.0, 3.0))
    point("Pt_Cam_Wing_R", (8.5, -3.0, 1.8))
    point("Pt_Cam_Wing_L", (-8.5, -3.0, 1.8))
    del GB


FUSELAGE_CG_S = 7.30


def build_budget():
    """The article's weight table line by line; places measured from the named nodes or [assumed]."""
    B, W, L, LB = MASS_BUDGET, P.WEIGHTS, P.LOAD, P.LB

    def add(part, lb, nodes=None, cg=None, size=None, **kw):
        d = dict(part=part, kg=lb * LB, **kw)
        d.update(dict(nodes=nodes) if nodes else dict(cg=cg, size=size))
        B.append(d)

    def lr(*names):
        return [f"{n.replace('*', s)}" for n in names for s in ("L", "R")]

    # spars and centre section carry the weight: 42 % of the chord [assumed], not the middle of the skin
    for s, sx in (("L", -1.0), ("R", 1.0)):
        add(f"wing_{s}", W["wing"] / 2, cg=(sx * 3.9, -6.35, 0.42), size=(8.6, 2.2, 0.35))
    add("tail_unit", W["tail"], lr("Stab_H_*", "Stab_V_*", "Elevator_*_Mesh", "Rudder_*_Mesh"))
    # the shell alone has its centre at 8.1 m; the heavy frames and longerons are in front, round the
    # flight deck, the bomb bay and the wing joint: [assumed] so that the centre of mass falls where the
    # article has it, 23.4 % MAC with the gear down
    add("fuselage", W["fuselage"], cg=(0.0, -FUSELAGE_CG_S, 0.15), size=(1.4, 13.0, 1.7))
    add("main_gear", W["gear_main"], lr("Gear_Main_*_Mesh", "Gear_Oleo_Main_*_Mesh", "Wheel_Main_*_Mesh"))
    add("nose_gear", W["gear_nose"], ["Gear_Nose_Mesh", "Nose_Steer_Mesh", "Wheel_Nose_Mesh"], centreline=True)
    add("tail_bumper", W["tail_bumper"], ["Tail_Bumper"])
    add("nacelles", W["nacelles"], lr("Nacelle_*", "Cowl_*"))
    add("engines_accessories", W["engines"] + W["accessories"] + W["starting"], lr("Engine_*"))
    add("propellers", W["propellers"], ["Prop_1_Mesh", "Prop_2_Mesh"])
    add("engine_controls", W["engine_controls"], cg=(0.0, -4.3, 0.2), size=(5.0, 2.0, 0.6))
    add("oil_tanks_piping", W["oil_tanks"] + W["oil_piping"], lr("Oil_Tank_*"))
    add("fuel_tanks_piping", W["fuel_tanks"] + W["fuel_piping"], MUST["fuel_tank_nodes"])
    add("instruments", W["instruments"], ["Instrument_Panel"], centreline=True)
    add("surface_controls", W["surface_controls"], cg=(0.0, -7.2, 0.3), size=(8.0, 12.0, 0.8))
    add("hydraulics", W["hydraulics"], cg=(0.0, -5.0, 0.1), size=(5.0, 3.0, 1.0))
    add("electrical_anti_ice", W["electrical"] + W["anti_ice"], cg=(0.0, -5.0, 0.2), size=(8.0, 6.0, 0.8))
    add("radio", W["radio"], cg=(0.0, -8.3, 0.2), size=(0.9, 1.2, 0.8))
    # turret at 4.9 m, five guns and their mounts in front of 3.5 m, waist and tail guns behind
    add("armament_fixed", W["armament"], cg=(0.0, -5.45, 0.3), size=(1.4, 11.0, 1.0))
    add("furnishings_armour", W["furnishings"], cg=(0.0, -4.9, 0.3), size=(1.2, 7.0, 1.2))
    MUST["empty_parts"] = len(B)
    add("crew_6", L["crew"], cg=MUST["crew_cg"], size=(1.0, 11.0, 1.0))
    add("oil", L["oil"] + L["trapped_oil"], lr("Oil_Tank_*"))
    # 434 gal: the two front tanks full (368), the rest in the rear ones
    front = [n for n in MUST["fuel_tank_nodes"] if "Front" in n]
    rear = [n for n in MUST["fuel_tank_nodes"] if "Rear" in n]
    fuel = L["fuel"] + L["trapped_fuel"]
    add("fuel_front", fuel * 368 / 434, front)
    add("fuel_rear", fuel * 66 / 434, rear)
    add("photo_pyrotechnics_armament", L["photographic"] + L["pyrotechnics"] + L["armament"], cg=(0.0, -6.0, 0.0), size=(1.2, 7.0, 0.8))
    add("ammunition", L["ammunition"], cg=(0.0, -5.9, 0.0), size=(1.2, 10.0, 0.6))
    add("bombs", L["bombs"], ["Bombs"])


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
    add("COL_Gear_Nose_box", "box", "Nose_Steer_Mesh", "Wheel_Nose_Mesh")
