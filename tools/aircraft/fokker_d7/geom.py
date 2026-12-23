"""Fokker D.VII no. 22.04 (15 Eskadra Mysliwska, Polish Air Force, September 1920): geometry.

build() fills the registries below. Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the front face of the propeller hub, Z = 0 on the thrust line (crankshaft axis),
    X = 0 on the centreline. A station s (metres aft of the datum) is y = -s.
build.py later re-bases everything to the centre of mass.

Calibration [plan] (README "Calibration"): Luranc sheets 35-1 / 35-2 (1975), photographed.
    side view (plany1)   95.6 px/m along (prop hub face .. rudder trailing edge = 6.985 m),
                         96.2 px/m vertical (thrust line at y 200 px)
    front view (plany1)  96.4 px/m spanwise (interplane struts 2 x 2.975 m, track 1.800 m)
    top view (plany2)    95.1 px/m spanwise (upper span 8.400 over the tips, 8.900 over the horns,
                         lower span 7.000), 95-98 px/m chordwise (chords 1.600 / 1.200)
The numbers below are metres, already converted; the pixel readings are in the README.
"""

import math

from lib import meshkit as mk
from lib.meshkit import Mesh, interp, lerp, merge

AIRCRAFT_ID = "fokker_d7"
AIRCRAFT_NAME = "Fokker D.VII no. 22.04, 15 Eskadra Mysliwska, Polish Air Force, September 1920"
SCHEMA = 1

IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

# ----------------------------------------------------------------------------------------------
# Dimensions
# ----------------------------------------------------------------------------------------------
LENGTH = 6.985  # [plan] Luranc side view dimension 6985
SPAN = 8.90  # [plan] Luranc 8900 (over the aileron horn balances); booklet 8.90
SPAN_TIPS = 8.40  # [plan] Luranc 8400 (upper wing over the tips proper)
SPAN_LOWER = 7.00  # [plan] Luranc 7000
HEIGHT = 2.85  # [plan] booklet technical data (web 2.75)
MAX_TAKEOFF_KG = 850.0  # [plan] booklet, Mercedes aircraft
EMPTY_KG = 650.0  # [plan] booklet, Mercedes aircraft

# wings [plan side + top view, section G-G]
UP_CHORD, LO_CHORD = 1.60, 1.20  # [plan] dimensions 1600 / 1200
UP_LE_S, LO_LE_S = 0.94, 1.52  # [plan side view 155 / 210.7 px]: stagger 0.58 m
UP_LE_Y, LO_LE_Y = -UP_LE_S, -LO_LE_S
UP_TE_Y, LO_TE_Y = UP_LE_Y - UP_CHORD, LO_LE_Y - LO_CHORD
# chord lines: z of the leading edge and incidence, fitted to the drawn top, bottom and trailing
# edge of each wing in the side view (README "Calibration": upper top 1.187, bottom 0.979, TE 0.96;
# lower top -0.30, bottom -0.455)
UP_LE_Z, UP_INC = 1.005, 1.6
LO_LE_Z, LO_INC = -0.420, 3.0
INCIDENCE = UP_INC
UP_HALF, LO_HALF = SPAN_TIPS / 2, SPAN_LOWER / 2
LE_CORNER_R = 0.15  # [plan top view] rounded leading-edge corner at the tips
LO_TE_CORNER_R = 0.10
UP_T_TIP, LO_T_TIP = 0.45, 0.55  # thickness at the tip / at the root [plan G-G vs H-H, I-I vs J-J]
LO_T_SCALE = 0.90  # lower wing section I-I is thinner than G-G [plan side view: 0.155 m]
UP_CUT_HW, UP_CUT_D = 0.35, 0.135  # trailing-edge cut-out over the cockpit [plan top view]
AIL_X0 = 2.27  # inboard end of the ailerons [plan top view]
AIL_C0, AIL_C1 = 0.19, 0.31  # aileron chord behind the hinge: inboard end, tip [plan top view]
AIL_HORN_X = SPAN / 2  # 4.45: horn balance overhangs the tip [plan, 8900 dimension]
AIL_HORN_FWD = 0.23  # horn reaches this far ahead of the hinge line [plan top view]
HINGE_GAP = 0.008
STRUT_X = 2.975  # interplane N strut [plan front view 286.75 px]
# airfoil G-G, normalised to the chord, z relative to the chord line [plan, traced]
AF_UP = [(0.0, 0.0), (0.0147, 0.0454), (0.0474, 0.0791), (0.0965, 0.0987), (0.1619, 0.1138),
         (0.2273, 0.1207), (0.2927, 0.1244), (0.3581, 0.1248), (0.4235, 0.1219), (0.4889, 0.1133),
         (0.5544, 0.1031), (0.6198, 0.0913), (0.6852, 0.0802), (0.7506, 0.0642), (0.816, 0.0474),
         (0.8814, 0.0298), (0.9468, 0.0123), (1.0, 0.0)]
AF_LO = [(0.0, 0.0), (0.0147, -0.0134), (0.0311, -0.0195), (0.0965, -0.0174), (0.1619, -0.0121),
         (0.2273, -0.0069), (0.2927, -0.0016), (0.3581, 0.0038), (0.4235, 0.0066), (0.4889, 0.0095),
         (0.5544, 0.0107), (0.6198, 0.0111), (0.6852, 0.0090), (0.7506, 0.0070), (0.816, 0.0049),
         (0.8814, 0.0037), (0.9468, 0.0025), (1.0, 0.0)]

# fuselage [plan side view (z), top view and sections A-E (half widths)]
FUS_S0, FUS_S1 = 0.21, 6.43  # radiator face .. tail post
# centre line of the top (crowned deck) and the bottom; FUS_ZS: where the flat sides end and the
# elliptical top arch begins; FUS_BC: depth of the curved belly (centre below the bottom corners)
# top line: straight, gently rising from the radiator shell to the cockpit, no dip over the
# cylinders (owner review; only the valve gear stands out of the top slot)
FUS_ZT = [(0.21, 0.56), (0.26, 0.585), (0.38, 0.595), (0.70, 0.600), (1.30, 0.605),
          (2.00, 0.612), (2.55, 0.62), (2.90, 0.61), (3.20, 0.57), (3.71, 0.52), (5.18, 0.385),
          (6.00, 0.32), (6.43, 0.30)]
FUS_ZS = [(0.21, 0.22), (0.30, 0.30), (0.45, 0.37), (1.00, 0.385), (2.03, 0.40), (3.22, 0.39), (4.55, 0.37),
          (5.18, 0.32), (6.00, 0.27), (6.43, 0.26)]
FUS_ZB = [(0.21, -0.03), (0.31, -0.156), (0.52, -0.286), (0.89, -0.39), (1.41, -0.437),
          (2.00, -0.47), (2.88, -0.478), (3.71, -0.433), (6.22, -0.208), (6.43, -0.19)]
FUS_BC = [(0.21, 0.03), (0.50, 0.09), (0.90, 0.09), (1.60, 0.0), (6.43, 0.0)]
FUS_HW = [(0.21, 0.35), (0.26, 0.365), (0.35, 0.37), (2.00, 0.375), (3.20, 0.368), (4.10, 0.342),
          (4.60, 0.322), (5.00, 0.29), (5.50, 0.215), (6.00, 0.12), (6.43, 0.03)]
NOSE_S1 = 0.39  # radiator shell / front ring ends, side and top panels begin [plan side view]
COWL_S1 = 1.62  # metal cowl panels end, fabric begins [plan side view, booklet 26/27 vs 34]
DECK_S1 = 2.42  # metal top deck (booklet 32/32a) ends at the cockpit
ENGINE_SLOT = (0.40, 1.32, 0.115)  # opening in the top cowl for the cylinder heads: s0, s1, half width
COCKPIT = (2.42, 3.12, 0.30)  # opening s0, s1, half width [plan side + top view, section F-F]
COCKPIT_E = 2.0  # opening outline exponent: 2 = round/oval in top view (owner review)

# tail [plan side + top view]
STAB_Z = 0.34
STAB_T = 0.040
ELEV_HINGE_S = 6.30
STAB_ROOT_LE_S = ELEV_HINGE_S - 1.22  # [plan] dimension 1220 (drawn 1.32: README)
STAB_TIP_X = 1.11
ELEV_CHORD = 0.51  # [plan] dimension 510
ELEV_TIP_X = 3.05 / 2  # [plan] dimension 3050
RUD_HINGE_S = 6.43
FIN_TOP_Z = 0.835  # fin apex at the rudder post [plan side view]

# undercarriage [plan side + front view]
WHEEL_R = 0.370  # 740 x 89 mm [web]; drawn 0.765 m diameter [plan]
TYRE_R = 0.0445
AXLE_S, AXLE_Z = 1.339, -1.260
TRACK = 1.80  # [plan] dimension 1800
AXLE_TRAVEL = 0.06
SKID_PIVOT = (0.0, -6.22, -0.205)
SKID_TIP = (0.0, -6.61, -0.40)

# powerplant [plan side view: six rocker bumps 107.5..182.5 px]
PROP_DIAMETER = 2.78  # [plan side view; front view circle 2.67, README]
CYL_S0, CYL_PITCH = 0.445, 0.16
ROCKER_Z = 0.655
GUN_X, GUN_Z = 0.13, 0.670  # gun bore axes: receivers sit on the deck, clear of skin [plan side view]
GUN_S = (1.25, 2.45)  # muzzle .. back of the receiver

EYE = (0.0, -2.90, 0.80)

MUST = {}  # numbers that other modules read back (filled by build())

# ----------------------------------------------------------------------------------------------
# Registries
# ----------------------------------------------------------------------------------------------
NODES = {}  # name -> dict(parent, kind, origin, axes, mesh, extras, lod, mods, hidden)
MASS_BUDGET = []  # dict(part, kg, nodes=[...], station=s?) or dict(part, kg, cg=(..), size=(..))
CONTROLS = []  # flight-control descriptions for extras.fsim.controls
COLLIDERS = []  # dict(name, shape, nodes=[...])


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
    """A further mesh moving with a pivot (markings, horns), in the pivot's _Mesh frame."""
    n = NODES[pivot_name + "_Mesh"]
    return node(name, pivot_name, "mesh", origin=n["origin"], axes=n["axes"], mesh=mesh, **kw)


def point(name, origin, parent="Aircraft", axes=IDENT, extras=None):
    return node(name, parent, origin=origin, axes=axes, extras=extras)


def hinge_frame(h, t):
    """Frame whose local X is the hinge axis h; t points to the trailing edge.

    Positive rotation about local X moves the trailing edge towards h x t.
    """
    x = mk.vnorm(h)
    y = mk.vnorm(mk.vsub(mk.vmul(t, -1.0), mk.vmul(x, mk.vdot(mk.vmul(t, -1.0), x))))
    z = mk.vcross(x, y)
    return (x, y, z)


def stations(a, b, step):
    n = max(1, int(round((b - a) / step)))
    return [a + (b - a) * k / n for k in range(n + 1)]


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
        c, n = face_info(m, i)
        m.fm[i] = fn(c, n)
    return m


def _flip(m, i):
    m.f[i] = tuple(reversed(m.f[i]))
    if m.fuv[i] is not None:
        m.fuv[i] = tuple(reversed(m.fuv[i]))


def outward(m, centre):
    """Flip faces whose normal points towards the given interior point (convex-ish solids)."""
    for i in range(len(m.f)):
        c, n = face_info(m, i)
        if mk.vdot(n, mk.vsub(c, centre)) < 0:
            _flip(m, i)
    return m


def outward_axis(m):
    """Flip faces whose normal points towards the fuselage axis at their own station (skins)."""
    for i in range(len(m.f)):
        c, n = face_info(m, i)
        s = min(max(-c[1], FUS_S0), FUS_S1)
        zc = (fus_zs(s) + fus_zb(s)) / 2
        if n[0] * c[0] + n[2] * (c[2] - zc) < 0:
            _flip(m, i)
    return m


# ----------------------------------------------------------------------------------------------
# Wings: upper (ailerons with horn balances, cut-out) and lower, one airfoil description
# ----------------------------------------------------------------------------------------------
WINGS = {
    "Upper": dict(half=UP_HALF, le_y=UP_LE_Y, chord=UP_CHORD, le_z=UP_LE_Z, inc=UP_INC,
                  t_tip=UP_T_TIP, t_scale=1.0, root_x=0.0),
    "Lower": dict(half=LO_HALF, le_y=LO_LE_Y, chord=LO_CHORD, le_z=LO_LE_Z, inc=LO_INC,
                  t_tip=LO_T_TIP, t_scale=LO_T_SCALE, root_x=0.0),
}


def ail_chord(x):
    return lerp(AIL_C0, AIL_C1, min(max((abs(x) - AIL_X0) / (UP_HALF - AIL_X0), 0.0), 1.0))


def ail_hinge_y(x):
    """Aileron hinge line (slanted: the aileron chord grows towards the tip)."""
    return UP_TE_Y + ail_chord(x)


def _corner(ax, x_end, r):
    """Set-back of a rounded corner of radius r ending at span x_end."""
    if ax <= x_end - r:
        return 0.0
    u = min((ax - (x_end - r)) / r, 1.0)
    return r * (1.0 - math.sqrt(max(1.0 - u * u, 0.0)))


def wing_le(w, x):
    W = WINGS[w]
    return W["le_y"] - _corner(abs(x), W["half"], LE_CORNER_R)


def wing_te(w, x):
    """Trailing edge of the wing including the aileron (upper) at span x."""
    W = WINGS[w]
    ax = abs(x)
    te = W["le_y"] - W["chord"]
    if w == "Upper":
        if ax < UP_CUT_HW:
            te += UP_CUT_D * math.sqrt(1.0 - (ax / UP_CUT_HW) ** 2)
        return te
    return te + _corner(ax, W["half"], LO_TE_CORNER_R)


def _af(c, upper):
    return interp(min(max(c, 0.0), 1.0), AF_UP if upper else AF_LO)


def thick_k(w, x):
    W = WINGS[w]
    return W["t_scale"] * lerp(1.0, W["t_tip"], min(abs(x) / W["half"], 1.0))


def tip_f(x, x_end, r):
    """Thickness factor of a closed tip: a quarter ellipse over the last r of the span, 1 inboard
    and 0 at x_end, so the section shrinks onto its camber line (README "Tips")."""
    u = (abs(x) - (x_end - r)) / r
    if u <= 0.0:
        return 1.0
    return math.sqrt(max(1.0 - min(u, 1.0) ** 2, 0.0))


def wing_pt(w, x, c, upper, dz=0.0, tf=None):
    """Point of wing w at span x and chord fraction c of the FULL reference chord (0 = LE).
    tf: thickness factor; default: the wing's own tip closing (tip_f at the wing tip)."""
    W = WINGS[w]
    y = W["le_y"] - c * W["chord"]
    z = W["le_z"] - c * W["chord"] * math.tan(math.radians(W["inc"]))
    if tf is None:
        tf = tip_f(x, W["half"], LE_CORNER_R)
    z += thick_k(w, min(abs(x), W["half"])) * tf * _af(c, upper) * W["chord"]
    return (x, y, z + dz)


def c_of_y(w, y):
    W = WINGS[w]
    return (W["le_y"] - y) / W["chord"]


def wing_surface_z(w, x, y, upper, dz=0.0):
    return wing_pt(w, x, c_of_y(w, y), upper, dz)[2]


def chord_line_z(w, x, y):
    return (wing_surface_z(w, x, y, True) + wing_surface_z(w, x, y, False)) / 2


N_AF = 24


def _ring_y(w, x, y0, y1, tf=None):
    """Airfoil ring between y0 (front) and y1 (rear) at span x: upper front->rear, lower back."""
    cs = [(1 - math.cos(math.pi * k / (N_AF - 1))) / 2 for k in range(N_AF)]
    ys = [lerp(y0, y1, c) for c in cs]
    up = [wing_pt(w, x, c_of_y(w, y), True, tf=tf) for y in ys]
    lo = [wing_pt(w, x, c_of_y(w, y), False, tf=tf) for y in reversed(ys)]
    lo = [(p[0], ys[-1 - k], p[2]) for k, p in enumerate(lo)]
    up = [(p[0], ys[k], p[2]) for k, p in enumerate(up)]
    # close the thin edges: at the leading edge of the wing the upper and lower meet anyway
    return up + lo[1:-1]


def surface_paint(w):
    """Lozenge print (upper colours) above the chord line, lighter lower print below."""
    def fn(c, n):
        return "Mat_Lozenge" if c[2] >= chord_line_z(w, c[0], c[1]) else "Mat_Lozenge_Under"
    return fn


TIP_ANGLES = (10, 20, 30, 40, 50, 60, 70, 78, 85, 90)


def round_plate(outline, thickness, mat=None, origin=(0.0, 0.0, 0.0), u=(1, 0, 0), v=(0, 1, 0),
                inset=0.02, flat=None, steps=6):
    """Tail-surface plate whose edge is closed like a fabric tip: round the whole outline the
    section follows a quarter ellipse (inward distance inset, half thickness) down to zero
    thickness, where the upper and lower skins meet and are welded (README "Tips").
    flat(a, b) -> True keeps full thickness and no inset (the butt joint at the centre line)."""
    w = mk.vnorm(mk.vcross(u, v))
    ca = sum(a for a, _ in outline) / len(outline)
    cb = sum(b for _, b in outline) / len(outline)
    h = thickness / 2

    def ring(bdeg, sign, mid=False):
        d_in = inset * (1.0 - math.cos(math.radians(bdeg)))
        off = sign * h * math.sin(math.radians(bdeg))
        pts = []
        for a, b in outline:
            if flat is not None and flat(a, b):
                p = mk.vadd(origin, mk.vadd(mk.vmul(u, a), mk.vmul(v, b)))
                o = sign * h
            else:
                da, db = a - ca, b - cb
                dd = math.hypot(da, db) or 1.0
                sc = max(dd - d_in, dd * 0.5) / dd
                p = mk.vadd(origin, mk.vadd(mk.vmul(u, ca + da * sc), mk.vmul(v, cb + db * sc)))
                o = off
            pts.append(mk.vadd(p, mk.vmul(w, o)))
        return pts

    angles = [90.0 * k / steps for k in range(steps + 1)]
    rings = [ring(b, -1.0) for b in reversed(angles)] + [ring(b, 1.0) for b in angles]
    m = weld(mk.loft(rings, mat, cap_start=True, cap_end=True))
    m.smooth_angle = 40.0
    return m


def _tip_stations(x_end, r):
    """Tip-zone stations spaced by angle; the last one (90 deg) is the closed, flat end ring."""
    return [x_end - r + r * math.sin(math.radians(a)) for a in TIP_ANGLES]


def weld(m, eps=1e-7):
    """Merge coincident vertices (the collapsed end ring of a closed tip, the meeting upper and
    lower rims of a rounded plate) so normals are shared across the edge; drops faces that
    collapse below three corners."""
    key, new_v, remap = {}, [], []
    for p in m.v:
        k = tuple(int(round(c / eps)) for c in p)
        if k not in key:
            key[k] = len(new_v)
            new_v.append(p)
        remap.append(key[k])
    f2, fm2, fuv2 = [], [], []
    for f, fm, fuv in zip(m.f, m.fm, m.fuv):
        idx, uvs = [], []
        for n_, i in enumerate(f):
            j = remap[i]
            if not idx or (idx[-1] != j):
                idx.append(j)
                uvs.append(fuv[n_] if fuv else None)
        if len(idx) > 1 and idx[0] == idx[-1]:
            idx.pop()
            uvs.pop()
        if len(set(idx)) >= 3:
            f2.append(tuple(idx))
            fm2.append(fm)
            fuv2.append(tuple(uvs) if fuv else None)
    m.v, m.f, m.fm, m.fuv = new_v, f2, fm2, fuv2
    return m


def build_wings():
    g = HINGE_GAP
    # ---- upper wing: fixed part, right half; left = mirror ------------------------------------
    xs = [0.0, 0.08, 0.16, 0.23, 0.29, 0.33, UP_CUT_HW] + stations(UP_CUT_HW, AIL_X0 - g, 0.25)[1:]
    rings = []
    for x in xs:
        rings.append(_ring_y("Upper", x, wing_le("Upper", x), wing_te("Upper", x)))
    ax = stations(AIL_X0 + g, UP_HALF - LE_CORNER_R, 0.24) + _tip_stations(UP_HALF, LE_CORNER_R)
    for x in ax:
        rings.append(_ring_y("Upper", x, wing_le("Upper", x), ail_hinge_y(x) + g))
    up = paint(weld(mk.loft(rings, None, cap_start=True)), surface_paint("Upper"))
    up.smooth_angle = 50.0
    static("Wing_Upper_R", "Exterior", up)
    static("Wing_Upper_L", "Exterior", up.mirrored_x())

    # ---- ailerons with the horn balance beyond the tip ---------------------------------------
    te = UP_TE_Y
    ail_x = [AIL_X0 + g + 1e-4] + stations(AIL_X0 + g, UP_HALF, 0.24)[1:]
    horn_r = 0.12  # thickness closes over the last 0.12 m of the horn [README "Tips"]
    arings = [_ring_y("Upper", x, ail_hinge_y(x) - g, te, tf=tip_f(x, AIL_HORN_X, horn_r)) for x in ail_x]
    # horn: outboard of the wing tip, its leading edge comes forward of the hinge line and rounds
    # off to the 8.90 m span [plan top view, detail sketch of the aileron]
    yh = ail_hinge_y(UP_HALF)
    horn_x = [UP_HALF + 0.01, UP_HALF + 0.05, UP_HALF + 0.09] + _tip_stations(AIL_HORN_X, horn_r)
    horn_x = [x for x in horn_x if x > UP_HALF + 0.005]
    for x in horn_x:
        u = (x - UP_HALF) / (AIL_HORN_X - UP_HALF)
        front = yh + AIL_HORN_FWD * math.sqrt(max(1.0 - u ** 2.2, 0.0)) * min(1.0, 0.35 + 3.0 * u)
        rear = te + 0.10 * (1.0 - math.sqrt(max(1.0 - u ** 3, 0.0)))
        # the end of the horn: both edges ease onto a short 0.14 m end edge (no step in plan)
        wgt = min(max((u - 0.80) / 0.20, 0.0), 1.0) ** 2
        front, rear = lerp(front, yh + 0.02, wgt), lerp(rear, yh - 0.12, wgt)
        arings.append(_ring_y("Upper", x, front, rear, tf=tip_f(x, AIL_HORN_X, horn_r)))
    ail = paint(weld(mk.loft(arings, None, cap_start=True)), surface_paint("Upper"))
    ail.smooth_angle = 50.0

    def hinge_pt(x):
        y = ail_hinge_y(x)
        return (x, y, chord_line_z("Upper", x, y))

    h0, h1 = hinge_pt(AIL_X0), hinge_pt(UP_HALF)
    d = mk.vsub(h1, h0)
    aft = (0.0, -1.0, 0.0)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a = (sx * h0[0], h0[1], h0[2])
        b = (sx * h1[0], h1[1], h1[2])
        # both hinge frames are set so that a positive angle moves the trailing edge down
        hx = (d[0], sx * d[1], sx * d[2])
        pivot(f"Aileron_Upper_{side}", "Exterior", a, ail if sx > 0 else ail.mirrored_x(),
              hinge_axes=hinge_frame(hx, aft))
        CONTROLS.append(dict(node=f"Aileron_Upper_{side}", kind="aileron", surface=f"Wing_Upper_{side}",
                             positive="trailing_edge_down", min_deg=-22.0, max_deg=22.0,
                             hinge=(a, b), command_sign=1.0 if sx > 0 else -1.0))

    # aileron horns (crank levers top and bottom, booklet 63c) and their cables into the wing
    xh = 3.20
    yhh = ail_hinge_y(xh) - 0.04
    zt = wing_surface_z("Upper", xh, yhh, True)
    zb = wing_surface_z("Upper", xh, yhh, False)
    horn = merge([
        mk.plate([(0, 0), (0.05, 0), (0.012, 0.10), (-0.004, 0.10)], 0.004, "Mat_Steel",
                 origin=(xh, yhh + 0.03, zt - 0.006), u=(0, -1, 0), v=(0, 0, 1)),
        mk.plate([(0, 0), (0.05, 0), (0.012, -0.10), (-0.004, -0.10)], 0.004, "Mat_Steel",
                 origin=(xh, yhh + 0.03, zb + 0.006), u=(0, -1, 0), v=(0, 0, 1)),
    ])
    child_mesh("Aileron_Upper_R_Horn", "Aileron_Upper_R", horn)
    child_mesh("Aileron_Upper_L_Horn", "Aileron_Upper_L", horn.mirrored_x())
    yw = yhh + 0.50
    cab = merge([
        mk.tube((xh, yhh + 0.02, zt + 0.09), (xh, yw, wing_surface_z("Upper", xh, yw, True) + 0.002),
                0.0018, 5, "Mat_Steel"),
        mk.tube((xh, yhh + 0.02, zb - 0.09), (xh, yw, wing_surface_z("Upper", xh, yw, False) - 0.002),
                0.0018, 5, "Mat_Steel"),
    ])
    static("Cables_Aileron_R", "Exterior", cab)
    static("Cables_Aileron_L", "Exterior", cab.mirrored_x())

    # ---- lower wing: one piece through the lower fuselage; right half, left = mirror ----------
    lx = stations(0.0, LO_HALF - LE_CORNER_R, 0.24) + _tip_stations(LO_HALF, LE_CORNER_R)
    lrings = [_ring_y("Lower", x, wing_le("Lower", x), wing_te("Lower", x)) for x in lx]
    lo = paint(weld(mk.loft(lrings, None, cap_start=True)), surface_paint("Lower"))
    lo.smooth_angle = 50.0
    static("Wing_Lower_R", "Exterior", lo)
    static("Wing_Lower_L", "Exterior", lo.mirrored_x())

    # ---- chequerboards: upper wing top near the tips, lower wing undersides [Ark.3 59L/59P] ----
    rect = MUST["uv"]["chequer_wing"]

    def decal(w, x0, x1, y0, y1, upper, uv_rect, nu=12, nv=12):
        def fn(s, t):
            if upper:
                x, y = lerp(x0, x1, s), lerp(y0, y1, t)
            else:
                x, y = lerp(x0, x1, t), lerp(y0, y1, s)
            return (x, y, wing_surface_z(w, x, y, upper, 0.003 if upper else -0.003))

        def uv(s, t):
            p = fn(s, t)
            return (lerp(uv_rect[0], uv_rect[2], (p[0] - x0) / (x1 - x0)),
                    lerp(uv_rect[1], uv_rect[3], (p[1] - y0) / (y1 - y0)))

        return mk.sheet(fn, nu if upper else nv, nv if upper else nu, "Mat_Markings", uv)

    def flip(r):  # port copy is a mirror image: swap u so that the pattern is not mirrored
        return (r[2], r[1], r[0], r[3])

    for side, sx in (("R", 1.0), ("L", -1.0)):
        rr = rect if sx > 0 else flip(rect)
        top = decal("Upper", 2.95, 4.00, -2.17, -1.12, True, rr)
        under = decal("Lower", 2.25, 3.25, -2.62, -1.62, False, rr)
        static(f"Wing_Upper_{side}_Markings", "Exterior", top if sx > 0 else top.mirrored_x(),
               keep_normals=True)
        static(f"Wing_Lower_{side}_Markings", "Exterior", under if sx > 0 else under.mirrored_x(),
               keep_normals=True)


def spar_y(w, c):
    W = WINGS[w]
    return W["le_y"] - c * W["chord"]


# ----------------------------------------------------------------------------------------------
# Fuselage: lofted sections; nose built from separate metal panels
# ----------------------------------------------------------------------------------------------
def fus_hw(s):
    return interp(s, FUS_HW)


def fus_zt(s):
    return interp(s, FUS_ZT)


def fus_zs(s):
    return min(interp(s, FUS_ZS), fus_zt(s) - 0.02)


def fus_zb(s):
    return interp(s, FUS_ZB)


def fus_bc(s):
    return interp(s, FUS_BC)


NB, NSD, NT = 11, 6, 19  # points: belly (incl. both corners), side (incl. ends), top arch (incl. ends)


def fus_section(s):
    """Section at station s as named point lists, each including its end points (shared):
    belly (left corner -> right corner), side_R (up), top (right -> left), side_L (down)."""
    hw, zt, zs, zb, bc = fus_hw(s), fus_zt(s), fus_zs(s), fus_zb(s), fus_bc(s)
    zc = zb + bc
    y = -s
    belly = []
    for k in range(NB):
        u = -1.0 + 2.0 * k / (NB - 1)
        belly.append((u * hw, y, zb + bc * u * u))
    side_r = [(hw, y, lerp(zc, zs, k / (NSD - 1))) for k in range(NSD)]
    top = []
    for k in range(NT):
        a = math.pi * k / (NT - 1)
        x = hw * math.cos(a)
        top.append((x, y, top_z(s, x, hw, zt, zs)))
    top[0], top[-1] = (hw, y, zs), (-hw, y, zs)
    side_l = [(-hw, y, lerp(zs, zc, k / (NSD - 1))) for k in range(NSD)]
    return dict(belly=belly, side_R=side_r, top=top, side_L=side_l)


def fus_ring(s):
    sec = fus_section(s)
    return sec["belly"][:-1] + sec["side_R"][:-1] + sec["top"][:-1] + sec["side_L"][:-1]


def crease(s):
    """0 = top arch tangent to the sides (rounded radiator shell), 1 = circular arch meeting the
    flat sides at a sharp longeron edge (sections A..D of the plans, owner review)."""
    return min(max((s - 0.30) / 0.15, 0.0), 1.0)


def top_z(s, x, hw, zt, zs):
    """Height of the top arch at half width |x|: a blend of the tangent ellipse (nose) and the
    circular segment through the two longeron corners and the centre line (rest of the hull)."""
    u = min(abs(x) / hw, 1.0)
    h = zt - zs
    ell = zs + h * math.sqrt(max(1.0 - u * u, 0.0))
    r = (hw * hw + h * h) / (2.0 * h)
    seg = zt - r + math.sqrt(max(r * r - (u * hw) ** 2, 0.0))
    w = crease(s)
    return (1.0 - w) * ell + w * seg


def fus_x_at(s, z):
    """Half width of the skin at station s and height z."""
    hw, zt, zs, zb, bc = fus_hw(s), fus_zt(s), fus_zs(s), fus_zb(s), fus_bc(s)
    if z > zs:
        if z >= zt:
            return 0.0
        lo, hi = 0.0, hw  # top_z falls monotonically with |x|
        for _ in range(40):
            mid = (lo + hi) / 2
            if top_z(s, mid, hw, zt, zs) > z:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    if z >= zb + bc or bc < 1e-4:
        return hw if z >= zb else 0.0
    return hw * math.sqrt(max((z - zb) / bc, 0.0))


def fus_z_at(s, x, top):
    """Height of the skin's top (or bottom) at station s and half width |x|."""
    hw, zt, zs, zb, bc = fus_hw(s), fus_zt(s), fus_zs(s), fus_zb(s), fus_bc(s)
    u = min(abs(x) / hw, 1.0)
    if top:
        return top_z(s, x, hw, zt, zs)
    return zb + bc * u * u


def _panel(name_parts, s_list, keep):
    rings = []
    for s in s_list:
        sec = fus_section(s)
        ring = []
        for k, part in enumerate(name_parts):
            pts = sec[part]
            ring += pts if k == len(name_parts) - 1 else pts[:-1]
        rings.append(ring)
    m = mk.loft(rings, None, closed=False)
    return outward_axis(m)


def _superellipse(s0, s1, hw, n=40, e=3.0):
    """Plan outline (x, y) of an opening: a superellipse from station s0 to s1."""
    cy, hl = -(s0 + s1) / 2, (s1 - s0) / 2
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        ca, sa = math.cos(a), math.sin(a)
        out.append((hw * math.copysign(abs(ca) ** (2 / e), ca), cy + hl * math.copysign(abs(sa) ** (2 / e), sa)))
    return out


def _prism(outline_xy, z0, z1):
    return mk.loft([[(x, y, z0) for x, y in outline_xy], [(x, y, z1) for x, y in outline_xy]], None,
                   cap_start=True, cap_end=True)


def _slot_cutter(s, z0, z1, w=0.030, side=1.0):
    """Cutter for a vertical louvre slot through the side skin (rounded ends)."""
    n = 8
    r = w / 2
    pts = []
    for k in range(n + 1):
        a = math.pi * k / n
        pts.append((-s + r * math.cos(a), z1 - r + r * math.sin(a)))
    for k in range(n + 1):
        a = math.pi + math.pi * k / n
        pts.append((-s + r * math.cos(a), z0 + r + r * math.sin(a)))
    x0 = fus_x_at(s, (z0 + z1) / 2)
    return mk.loft([[(side * (x0 - 0.04), y, z) for y, z in pts], [(side * (x0 + 0.04), y, z) for y, z in pts]],
                   None, cap_start=True, cap_end=True)


# louvre slots on the side cowl panels [plan side view, both sides; booklet 34L/34P]:
# (station, z bottom, z top)
LOUVRES = [(0.59, -0.09, 0.10), (0.785, -0.11, 0.16), (1.11, -0.09, 0.21), (1.19, 0.10, 0.31),
           (1.27, 0.12, 0.31), (1.386, -0.32, -0.01), (1.45, -0.32, -0.01), (1.517, -0.32, -0.01)]
HATCH = (0.85, 1.06, -0.10, 0.22)  # rectangular access hatch: s0, s1, z0, z1 [plan side view]
VENT = (1.28, -0.234, 0.052)  # round opening: s, z, radius [plan side view]


def build_fuselage():
    # ---- rear fuselage (fabric over steel tube), s COWL_S1 .. tail post ------------------------
    st = [COWL_S1, 1.75, 1.90, 2.05, 2.20, 2.35, 2.42, 2.55, 2.70, 2.85, 3.00, 3.12, 3.30, 3.50, 3.71,
          4.00, 4.30, 4.60, 4.90, 5.18, 5.45, 5.75, 6.00, 6.22, FUS_S1]
    m = mk.loft([fus_ring(s) for s in st], None, cap_start=True, cap_end=True)
    outward_axis(m)

    def mat(c, n):
        s = -c[1]
        if s < DECK_S1 and n[2] > 0.35:
            return "Mat_Olive"
        if n[2] < -0.6:
            return "Mat_Lozenge_Under"
        return "Mat_Lozenge"

    paint(m, mat)
    m.smooth_angle = 18.0  # keeps the longeron edges (sides / top arch) sharp
    cuts = []
    co = _superellipse(COCKPIT[0], COCKPIT[1], COCKPIT[2], 64, COCKPIT_E)
    cuts.append(("cut", _prism(co, 0.25, 0.95)))
    # belt feed slots in the top deck under the right side of each gun receiver [booklet 49/50]
    for gx in (-GUN_X, GUN_X):
        sl = [(gx + 0.035 + dx, -(2.05 + dy)) for dx, dy in ((-0.015, -0.07), (0.015, -0.07),
                                                             (0.015, 0.07), (-0.015, 0.07))]
        cuts.append(("cut", _prism(sl, 0.40, 0.80)))
    static("Fuselage", "Exterior", m, mods=[("solidify", 0.004, "Mat_Fabric_Inner")] + cuts)
    MUST["cockpit_outline"] = co

    # ---- nose: radiator shell, side panels, top panels, belly [booklet 29, 34, 32, 43] --------
    front_s = [FUS_S0, 0.24, 0.28, 0.33, NOSE_S1]
    cowl_s = [NOSE_S1, 0.47, 0.55, 0.64, 0.74, 0.85, 0.96, 1.08, 1.20, 1.32, 1.42, 1.52, COWL_S1]
    solid = ("solidify", 0.003, "Mat_Metal_Inner")
    fr = paint(_panel(["side_R", "top", "side_L"], front_s, True), lambda c, n: "Mat_Olive")
    static("Cowl_Front", "Exterior", fr, mods=[solid])
    belly = paint(_panel(["belly"], [FUS_S0] + cowl_s[1:] if False else front_s + cowl_s[1:], True),
                  lambda c, n: "Mat_Olive")
    static("Cowl_Belly", "Exterior", belly, mods=[solid])
    top = paint(_panel(["top"], cowl_s, True), lambda c, n: "Mat_Olive")
    e0, e1, ehw = ENGINE_SLOT
    slot = _superellipse(e0, e1, ehw, 40, 6.0)
    top_cuts = [("cut", _prism(slot, 0.30, 0.90))]
    static("Cowl_Top", "Exterior", top, mods=[solid] + top_cuts)
    side = paint(_panel(["side_R"], cowl_s, True), lambda c, n: "Mat_Olive")
    cuts = [("cut", _slot_cutter(s, z0, z1)) for s, z0, z1 in LOUVRES]
    vs, vz, vr = VENT
    vx = fus_x_at(vs, vz)
    cuts.append(("cut", mk.tube((vx - 0.04, -vs, vz), (vx + 0.04, -vs, vz), vr, 16)))
    static("Cowl_Side_R", "Exterior", side, mods=[solid] + cuts)
    static("Cowl_Side_L", "Exterior", side.mirrored_x(),
           mods=[solid] + [(k, c.mirrored_x()) for k, c in cuts])

    # louvre lips (small hoods over each slot), access hatch, vent flange, panel seams
    det = []
    for s, z0, z1 in LOUVRES:
        x = fus_x_at(s, (z0 + z1) / 2)
        det.append(mk.box((x + 0.006, -s + 0.022, (z0 + z1) / 2), (0.010, 0.012, z1 - z0 + 0.01),
                          "Mat_Olive"))
    h0, h1, hz0, hz1 = HATCH
    xh = fus_x_at((h0 + h1) / 2, (hz0 + hz1) / 2)
    hatch_ol = []
    r = 0.025
    for cy, cz, a0 in ((-h1 + r, hz0 + r, 180), (-h0 - r, hz0 + r, 270), (-h0 - r, hz1 - r, 0),
                       (-h1 + r, hz1 - r, 90)):
        for k in range(5):
            a = math.radians(a0 + 90 * k / 4)
            hatch_ol.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    det.append(mk.plate(hatch_ol, 0.003, "Mat_Olive", origin=(xh + 0.0035, 0, 0), u=(0, 1, 0),
                        v=(0, 0, 1)))
    for cy, cz in ((-h0 - 0.02, hz1 - 0.02), (-h1 + 0.02, hz1 - 0.02), (-h0 - 0.02, hz0 + 0.02),
                   (-h1 + 0.02, hz0 + 0.02)):
        det.append(mk.tube((xh + 0.004, cy, cz), (xh + 0.008, cy, cz), 0.007, 8, "Mat_Steel"))
    det.append(mk.torus((vx + 0.003, -vs, vz), (1, 0, 0), vr + 0.006, 0.004, 20, 5, "Mat_Steel_Dark"))
    seams = []
    for s in (NOSE_S1, COWL_S1):
        pts = [(x + 0.0015 * (1 if x >= 0 else -1), y, z) for x, y, z in fus_section(s)["side_R"]]
        seams.append(mk.polytube(pts, 0.0025, 4, "Mat_Steel_Dark"))
    zl = 0.37  # lower edge of the top cowl panel [plan side view]
    pts = [(fus_x_at(s, zl) + 0.0015, -s, zl) for s in stations(0.51, 1.39, 0.08)]
    seams.append(mk.polytube(pts, 0.0025, 4, "Mat_Steel_Dark"))
    d = merge(det + seams)
    static("Cowl_Details_R", "Exterior", d)
    static("Cowl_Details_L", "Exterior", d.mirrored_x())

    # radiator face: front plate with the core opening and the shaft hole [plan front view,
    # booklet 29 / 29a]; filler cap on top [plan side view]
    sec = fus_section(FUS_S0)
    outline = [(x, z) for x, _, z in sec["belly"][:-1] + sec["side_R"][:-1] + sec["top"][:-1] +
               sec["side_L"][:-1]]
    face = mk.plate(outline, 0.008, "Mat_Olive", origin=(0, -FUS_S0 + 0.004, 0), u=(1, 0, 0),
                    v=(0, 0, 1))
    core_cut = mk.box((0.0, -FUS_S0, 0.23), (0.60, 0.10, 0.34))
    shaft_cut = mk.tube((0, -FUS_S0 + 0.06, 0.0), (0, -FUS_S0 - 0.06, 0.0), 0.055, 20)
    static("Radiator_Shell", "Exterior", face, mods=[("cut", core_cut), ("cut", shaft_cut)])
    cap = merge([
        mk.tube((0.0, -0.405, fus_zt(0.405) - 0.01), (0.0, -0.405, 0.625), 0.030, 16, "Mat_Brass"),
        mk.tube((0.0, -0.405, 0.625), (0.0, -0.405, 0.650), 0.040, 16, "Mat_Brass"),
        mk.obox((-0.045, -0.405, 0.655), (0.045, -0.405, 0.655), 0.012, 0.012, "Mat_Brass"),
    ])
    static("Radiator_Filler_Cap", "Exterior", cap)

    # lifting handles X7 / X8 on the rear fuselage [booklet wire template]
    hl = []
    for sx in (-1.0, 1.0):
        x = sx * (fus_x_at(5.75, 0.0) + 0.002)
        hl.append(mk.polytube([(x, -5.68, 0.0), (x + sx * 0.05, -5.70, 0.0), (x + sx * 0.05, -5.82, 0.0),
                               (x, -5.84, 0.0)], 0.007, 6, "Mat_Steel"))
    static("Lifting_Handles", "Exterior", merge(hl))

    # ---- fuselage markings: "22.04" and the chequerboard on both sides, chequer on the rudder --
    uv = MUST["uv"]

    def side_decal(s0, s1, z0, z1, rect, sx, nu=10, nv=6):
        def fn(i, j):
            t = i if sx < 0 else 1.0 - i  # u runs aft on the port side, forward on the starboard
            s = lerp(s0, s1, t)
            z = lerp(z0, z1, j)
            return (sx * (fus_x_at(s, z) + 0.004), -s, z)

        def uvf(i, j):
            return (lerp(rect[0], rect[2], i), lerp(rect[1], rect[3], j))

        return mk.sheet(fn, nu, nv, "Mat_Markings", uvf)

    port, stbd = [], []
    for sx, out in ((-1.0, port), (1.0, stbd)):
        out.append(side_decal(3.22, 3.98, -0.18, 0.08, uv["number"], sx, 12, 4))
        out.append(side_decal(4.08, 4.58, -0.22, 0.28, uv["chequer"], sx, 8, 8))
    static("Fuselage_Markings_Port", "Exterior", merge(port), keep_normals=True)
    static("Fuselage_Markings_Starboard", "Exterior", merge(stbd), keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def build_tail():
    g = HINGE_GAP

    def lz(c, n):
        return "Mat_Lozenge" if c[2] >= STAB_Z else "Mat_Lozenge_Under"

    hy = -ELEV_HINGE_S
    hw_root = fus_hw(STAB_ROOT_LE_S) - 0.01
    stab = [(0.0, -STAB_ROOT_LE_S + 0.02), (hw_root * 0.6, -STAB_ROOT_LE_S + 0.01),
            (hw_root, -STAB_ROOT_LE_S - 0.01), (STAB_TIP_X - 0.06, hy + 0.10),
            (STAB_TIP_X, hy + g + 0.02), (STAB_TIP_X, hy + g), (0.0, hy + g)]
    st = round_plate(stab, STAB_T, None, origin=(0, 0, STAB_Z), inset=0.025,
                       flat=lambda a, b: abs(a) < 1e-9)
    paint(st, lz)
    static("Stab_H_R", "Exterior", st)
    static("Stab_H_L", "Exterior", st.mirrored_x())

    # elevator (each half) with its horn balance reaching forward beyond the stabiliser tip
    te = hy - ELEV_CHORD
    tx = ELEV_TIP_X
    elev = [(0.075, hy - g), (STAB_TIP_X + g, hy - g), (STAB_TIP_X + g, hy + 0.20),
            (STAB_TIP_X + 0.09, hy + 0.255), (STAB_TIP_X + 0.20, hy + 0.255), (tx - 0.10, hy + 0.17),
            (tx - 0.02, hy + 0.05), (tx, hy - 0.08), (tx - 0.02, hy - 0.22), (tx - 0.08, hy - 0.34),
            (tx - 0.20, te + 0.07), (tx - 0.38, te + 0.005), (0.60, te), (0.30, te + 0.01),
            (0.10, te + 0.05), (0.075, hy - 0.13)]
    el = round_plate(elev, STAB_T * 0.85, None, origin=(0, 0, STAB_Z), inset=0.025)
    paint(el, lz)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a = (sx * 0.075, hy, STAB_Z)
        b = (sx * (STAB_TIP_X + g), hy, STAB_Z)
        pivot(f"Elevator_{side}", "Exterior", a, el if sx > 0 else el.mirrored_x(),
              hinge_axes=hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        CONTROLS.append(dict(node=f"Elevator_{side}", kind="elevator", surface=f"Stab_H_{side}",
                             positive="trailing_edge_down", min_deg=-25.0, max_deg=25.0,
                             hinge=(a, b), command_sign=1.0))

    # fin 71/72: the small triangle ahead of the rudder post [plan side view]
    ry = -RUD_HINGE_S
    fin = [(-5.18, STAB_Z + 0.02), (ry + g, STAB_Z + 0.02), (ry + g, FIN_TOP_Z)]
    fm = round_plate(fin, 0.030, "Mat_Lozenge", origin=(0, 0, 0), u=(0, 1, 0), v=(0, 0, 1),
                       inset=0.015)
    static("Stab_V", "Exterior", fm)
    # rudder 70 with the horn balance over the fin [plan side view, traced: dimensions 810 (horn
    # front .. trailing edge) and 1300 (height)]: one smooth "D" from the bottom of the post round
    # the trailing edge and the top to the horn front; the horn's lower edge runs parallel to the
    # fin leading edge, a gap above it, so the fin's edge carries on into the horn's outline
    def z_le(s_):
        return STAB_Z + 0.02 + (s_ - 5.18) * (FIN_TOP_Z - STAB_Z - 0.02) / (RUD_HINGE_S - g - 5.18)

    trace = [(781, 540), (800, 538), (830, 530), (860, 514), (888, 492), (910, 462), (926, 425),
             (935, 380), (937, 330), (931, 280), (920, 236), (903, 199), (880, 173), (850, 158),
             (815, 153), (778, 157), (748, 170), (728, 191), (714, 222), (708, 252)]
    sx_ = 0.81 / (937 - 708)
    sz_ = 1.30 / (540 - 154)
    knots = [(6.175 + (X - 708) * sx_, 1.125 - (Y - 154) * sz_) for X, Y in trace]
    knots[0] = (RUD_HINGE_S + g, -0.175)
    knots[-1] = (6.175, z_le(6.175) + g)
    curve = []
    ext = [knots[0]] + knots + [knots[-1]]
    for k in range(len(knots) - 1):  # Catmull-Rom through the traced points
        p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
        for j in range(4):
            t = j / 4
            curve.append(tuple(0.5 * (2 * p1[i] + (-p0[i] + p2[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t * t
                                      + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t ** 3) for i in range(2)))
    curve.append(knots[-1])
    lower = [(lerp(6.175, RUD_HINGE_S + g, k / 4), z_le(lerp(6.175, RUD_HINGE_S + g, k / 4)) + g)
             for k in range(1, 5)]
    rud = [(-s_, z_) for s_, z_ in curve + lower]
    MUST["rudder_outline"] = rud
    rm = round_plate(rud, 0.034, "Mat_Lozenge", origin=(0, 0, 0), u=(0, 1, 0), v=(0, 0, 1),
                       inset=0.02)
    z_lo, z_hi = -0.175, FIN_TOP_Z
    pivot("Rudder", "Exterior", (0.0, ry, (z_lo + z_hi) / 2), rm,
          hinge_axes=hinge_frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)))
    CONTROLS.append(dict(node="Rudder", kind="rudder", surface="Stab_V",
                         positive="trailing_edge_left", min_deg=-30.0, max_deg=30.0,
                         hinge=((0.0, ry, 1.125), (0.0, ry, z_lo)), command_sign=1.0))
    rect = MUST["uv"]["chequer"]
    dec = []
    for sx in (-1.0, 1.0):
        s0, s1, z0, z1 = 6.47, 6.92, 0.20, 0.65

        def fn(i, j, sx=sx):
            t = i if sx < 0 else 1.0 - i
            return (sx * 0.019, -lerp(s0, s1, t), lerp(z0, z1, j))

        dec.append(mk.sheet(fn, 2, 2, "Mat_Markings",
                            lambda i, j: (lerp(rect[0], rect[2], i), lerp(rect[1], rect[3], j))))
    child_mesh("Rudder_Markings", "Rudder", merge(dec), keep_normals=True)

    # tailplane struts from the bottom longeron to the stabiliser underside [plan side view]
    t = merge([mk.strut((0.62, -5.95, STAB_Z - 0.018), (fus_hw(5.95) - 0.01, -5.95, fus_zb(5.95) + 0.02),
                        0.035, 0.014, 10, "Mat_Olive")])
    static("Tail_Struts_R", "Exterior", t)
    static("Tail_Struts_L", "Exterior", t.mirrored_x())

    # control horns and cables
    eh = merge([
        mk.plate([(0, 0), (0.05, 0), (0.03, 0.10), (0.015, 0.10)], 0.004, "Mat_Steel",
                 origin=(0.20, hy - 0.01, STAB_Z + 0.014), u=(0, -1, 0), v=(0, 0, 1)),
        mk.plate([(0, 0), (0.05, 0), (0.03, -0.10), (0.015, -0.10)], 0.004, "Mat_Steel",
                 origin=(0.20, hy - 0.01, STAB_Z - 0.014), u=(0, -1, 0), v=(0, 0, 1)),
    ])
    child_mesh("Elevator_R_Horn", "Elevator_R", eh)
    child_mesh("Elevator_L_Horn", "Elevator_L", eh.mirrored_x())
    rh = merge([mk.plate([(0, -0.02), (0.11, -0.008), (0.11, 0.008), (0, 0.02)], 0.004, "Mat_Steel",
                         origin=(sx * 0.017, ry - 0.03, 0.05), u=(sx, 0, 0), v=(0, 0, 1))
                for sx in (-1.0, 1.0)])
    child_mesh("Rudder_Horn", "Rudder", rh)
    cables = []
    for sx in (-1.0, 1.0):
        cables.append(mk.tube((sx * 0.21, hy - 0.03, STAB_Z + 0.11),
                              (sx * fus_x_at(5.30, 0.25), -5.30, 0.25), 0.0018, 5, "Mat_Steel"))
        cables.append(mk.tube((sx * 0.21, hy - 0.03, STAB_Z - 0.11),
                              (sx * fus_x_at(5.25, 0.0), -5.25, 0.0), 0.0018, 5, "Mat_Steel"))
        cables.append(mk.tube((sx * 0.127, ry - 0.03, 0.05),
                              (sx * fus_x_at(5.40, -0.05), -5.40, -0.05), 0.0018, 5, "Mat_Steel"))
    static("Tail_Control_Cables", "Exterior", merge(cables))


# ----------------------------------------------------------------------------------------------
# Struts (no interplane bracing wires on the D.VII), cabane
# ----------------------------------------------------------------------------------------------
def _ferrules(p0, p1, r):
    d = mk.vnorm(mk.vsub(p1, p0))
    return merge([mk.tube(mk.vadd(p, mk.vmul(d, -0.025)), mk.vadd(p, mk.vmul(d, 0.025)), r, 8,
                          "Mat_Steel") for p in (mk.vadd(p0, mk.vmul(d, 0.04)),
                                                 mk.vsub(p1, mk.vmul(d, 0.04)))])


def wire(p0, p1, turnbuckle=True):
    parts = [mk.tube(p0, p1, 0.0018, 4, "Mat_Steel", caps=False)]
    if turnbuckle:
        d = mk.vnorm(mk.vsub(p1, p0))
        parts.append(mk.tube(mk.vadd(p0, mk.vmul(d, 0.05)), mk.vadd(p0, mk.vmul(d, 0.13)), 0.005, 6,
                             "Mat_Steel"))
    return merge(parts)


def under_upper(x, y, dz=-0.003):
    return (x, y, wing_surface_z("Upper", x, y, False) + dz)


def over_lower(x, y, dz=0.003):
    return (x, y, wing_surface_z("Lower", x, y, True) + dz)


CABANE_X = 0.98  # [plan front view]: the cabane meets the upper wing at +-0.98 m


def build_struts():
    # interplane N strut (booklet 75/75a): front leg, rear leg, diagonal lower front -> upper rear
    x = STRUT_X
    lf, lr = over_lower(x, -1.75), over_lower(x, -2.24)
    uf, ur = under_upper(x, -1.22), under_upper(x, -1.86)
    m = merge([mk.strut(lf, uf, 0.070, 0.028, 12, "Mat_Olive"), mk.strut(lr, ur, 0.070, 0.028, 12, "Mat_Olive"),
               mk.strut(lf, ur, 0.060, 0.024, 12, "Mat_Olive"),
               _ferrules(lf, uf, 0.018), _ferrules(lr, ur, 0.018)])
    static("Strut_Interplane_R", "Exterior", m)
    static("Strut_Interplane_L", "Exterior", m.mirrored_x())

    # cabane (booklet 76-78): each side two legs from the front spar to the fuselage side by the
    # engine bearers, and a rear leg to the rear spar [plan side + front view]
    apex_f = under_upper(CABANE_X, -1.22)
    apex_r = under_upper(CABANE_X, -1.86)
    f1 = (fus_x_at(0.70, 0.135) + 0.012, -0.70, 0.135)
    f2 = (fus_x_at(0.98, -0.38) + 0.012, -0.98, -0.38)
    cab = merge([mk.strut(f1, apex_f, 0.060, 0.024, 12, "Mat_Olive"),
                 mk.strut(f2, apex_f, 0.060, 0.024, 12, "Mat_Olive"),
                 mk.strut(f2, apex_r, 0.060, 0.024, 12, "Mat_Olive"),
                 _ferrules(f1, apex_f, 0.016), _ferrules(f2, apex_r, 0.016),
                 mk.box(f1, (0.02, 0.06, 0.05), "Mat_Steel_Dark"),
                 mk.box(f2, (0.02, 0.07, 0.05), "Mat_Steel_Dark")])
    static("Cabane_R", "Exterior", cab)
    static("Cabane_L", "Exterior", cab.mirrored_x())
    MUST["cabane_feet"] = (f1, f2)

    # tail bracing wires (the only external wires besides the undercarriage) [booklet notes]
    tw = []
    for sx in (-1.0, 1.0):
        tw.append(wire((sx * 0.012, -6.20, 0.70), (sx * 0.80, -6.05, STAB_Z + 0.02), False))
    static("Wires_Tail", "Exterior", merge(tw))


# ----------------------------------------------------------------------------------------------
# Undercarriage: two V struts per side, axle wing, wheels with covers, tail skid
# ----------------------------------------------------------------------------------------------
AXLE_WING = (1.10, 1.80, 0.86)  # s0, s1, half span [plan side + front view]


def build_gear():
    half = TRACK / 2
    ay = -AXLE_S
    # axle wing (booklet 79-81): an airfoil fairing round the axle, between the wheels
    s0, s1, hs = AXLE_WING
    ch = s1 - s0
    rings = []
    for x in (-hs, -hs + 0.02, -0.6, -0.3, 0.0, 0.3, 0.6, hs - 0.02, hs):
        ring = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            c = (1 - math.cos(a)) / 2
            t = 0.075 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c +
                         0.2843 * c ** 3 - 0.1015 * c ** 4) / 0.1003
            zz = AXLE_Z + 0.01 + (t if a < math.pi else -t) * (0.92 if abs(x) > hs - 0.03 else 1.0)
            ring.append((x, -s0 - c * ch, zz))
        rings.append(ring)
    aw = mk.loft(rings, "Mat_Olive", cap_start=True, cap_end=True)
    aw.smooth_angle = 50.0
    static("Axle_Wing", "Exterior", aw)

    # V struts 86 (front) / 87 (rear) from the fuselage bottom to the axle wing [plan]
    foot = (0.63, ay + 0.03, AXLE_Z + 0.06)
    ft = (0.33, -0.97, fus_z_at(0.97, 0.33, False) + 0.01)
    rt = (0.33, -1.73, fus_z_at(1.73, 0.33, False) + 0.01)
    leg = merge([mk.strut(ft, mk.vadd(foot, (0, 0.03, 0)), 0.065, 0.026, 12, "Mat_Olive"),
                 mk.strut(rt, mk.vadd(foot, (0, -0.03, 0)), 0.065, 0.026, 12, "Mat_Olive"),
                 mk.box(foot, (0.04, 0.12, 0.04), "Mat_Steel_Dark"),
                 mk.box(mk.vadd(ft, (0, 0, -0.008)), (0.05, 0.07, 0.016), "Mat_Steel_Dark"),
                 mk.box(mk.vadd(rt, (0, 0, -0.008)), (0.05, 0.07, 0.016), "Mat_Steel_Dark")])
    static("Gear_Legs_R", "Exterior", leg)
    static("Gear_Legs_L", "Exterior", leg.mirrored_x())
    fl, rl = (-ft[0], ft[1], ft[2]), (-rt[0], rt[1], rt[2])
    kr, kl = (foot[0], foot[1] + 0.03, foot[2]), (-foot[0], foot[1] + 0.03, foot[2])
    krr, klr = (foot[0], foot[1] - 0.03, foot[2]), (-foot[0], foot[1] - 0.03, foot[2])
    static("Gear_Bracing_Wires", "Exterior", merge([  # X19 / X20: cross wires front and rear
        wire(ft, kl, False), wire(fl, kr, False), wire(rt, klr, False), wire(rl, krr, False)]))

    axle = merge([mk.tube((-half - 0.06, ay, AXLE_Z), (half + 0.06, ay, AXLE_Z), 0.022, 12, "Mat_Steel")]
                 + [mk.torus((sx * xx, ay, AXLE_Z + 0.015), (1, 0, 0), 0.045, 0.012, 14, 6, "Mat_Bungee")
                    for sx in (-1, 1) for xx in (0.70, 0.74, 0.78)])
    pivot("Gear_Axle", "Exterior", (0.0, ay, AXLE_Z), axle,
          extras={"control": {"axis": "Y", "unit": "m", "min": 0.0, "max": AXLE_TRAVEL, "rest": 0.0,
                              "kind": "suspension_translation"}})

    # wheel 740 x 89 with fabric covers both sides (booklet 82-85): tyre, covers, hub cap
    rm = WHEEL_R - TYRE_R
    tyre = mk.torus((0, 0, 0), (1, 0, 0), rm, TYRE_R, 40, 12, "Mat_Rubber")
    cover = []
    for sgn in (-1.0, 1.0):
        prof = [(rm - 0.002, sgn * 0.030), (rm * 0.75, sgn * 0.040), (rm * 0.45, sgn * 0.052),
                (0.07, sgn * 0.062), (0.05, sgn * 0.066), (1e-4, sgn * 0.068)]
        cover.append(mk.lathe(prof, (0, 0, 0), (1, 0, 0), 32, "Mat_Wheel_Cover"))
        cover.append(mk.tube((sgn * 0.066, 0, 0), (sgn * 0.078, 0, 0), 0.045, 16, "Mat_Steel"))
    wheel = merge([tyre] + cover)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * half, ay, AXLE_Z)
        wm = wheel.copy() if sx > 0 else wheel.mirrored_x()
        wm.translate(o)
        pivot(f"Wheel_Main_{side}", "Gear_Axle", o, wm,
              extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        point(f"Pt_Gear_Contact_Main_{side}", (sx * half, ay, AXLE_Z - WHEEL_R),
              extras={"gear": {"radius_m": WHEEL_R, "strut_travel_m": AXLE_TRAVEL,
                               "spring_axis": "+Y"}})

    # tail skid 44 / 44a: ash skid with steel shoe on a pivot, bungee [plan side view]
    sp_, st = SKID_PIVOT, SKID_TIP
    nose = (0.0, sp_[1] + 0.10, sp_[2] + 0.04)
    skid = merge([
        mk.obox(nose, st, 0.030, 0.040, "Mat_Wood_Strut", up=(0, 1, 0)),
        mk.obox(mk.vlerp(nose, st, 0.75), mk.vadd(st, (0, -0.01, -0.012)), 0.034, 0.016, "Mat_Steel",
                up=(0, 1, 0)),
        mk.tube((-0.025, sp_[1], sp_[2]), (0.025, sp_[1], sp_[2]), 0.007, 8, "Mat_Steel"),
    ])
    pivot("Tail_Skid", "Exterior", sp_, skid,
          extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 10.0, "rest": 0.0,
                              "kind": "suspension_rotation", "positive": "tip_up"}})
    zs_ = lerp(sp_[2], st[2], 0.55)
    ys_ = lerp(sp_[1], st[1], 0.55)
    mount = [mk.polytube([(0.0, ys_ + 0.02, fus_zb(-ys_) + 0.005), (0.0, ys_ + 0.01, lerp(fus_zb(-ys_), zs_, 0.5)),
                          (0.0, ys_, zs_ + 0.03)], 0.011, 8, "Mat_Bungee")]
    for sx in (-1.0, 1.0):
        mount.append(mk.tube((sx * 0.025, sp_[1], sp_[2]), (sx * 0.025, sp_[1] + 0.06, fus_zb(-sp_[1] - 0.06) + 0.005),
                             0.008, 6, "Mat_Steel_Dark"))
    static("Tail_Skid_Mount", "Exterior", merge(mount))
    point("Pt_Gear_Contact_Tail", (0.0, st[1], st[2] - 0.02),
          extras={"gear": {"radius_m": 0.0, "strut_travel_m": 0.05, "spring_axis": "+Y"}})


# ----------------------------------------------------------------------------------------------
# Engine bay: fixed Mercedes D.IIIa inline six, radiator, guns (only the propeller turns)
# ----------------------------------------------------------------------------------------------
def cyl_y(i):
    return -(CYL_S0 + CYL_PITCH * i)


CYL_R = 0.074  # water jacket [web: bore 140 mm; jackets nearly touching at 0.16 m pitch]
CYL_TOP = 0.585


def exhaust_stub(i, n=10):
    """One stub: out of the right side of the head, over the top cowl, down into the collector."""
    y = cyl_y(i)
    xc = fus_hw(-y) + 0.055
    zc = 0.40
    zd = fus_z_at(-y, 0.20, True) + 0.035
    p0, p1, p2, p3 = (0.065, y, 0.535), (0.13, y, zd + 0.03), (xc, y, zd + 0.02), (xc, y - 0.02, zc + 0.03)
    out = []
    for k in range(n + 1):
        t = k / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append(tuple(a * p0[j] + b * p1[j] + c * p2[j] + d * p3[j] for j in range(3)))
    return out


def build_engine():
    # crankcase and sump inside the cowl, propeller shaft housing [plan side view, booklet 14]
    case = merge([
        mk.box((0.0, -0.84, 0.08), (0.26, 0.98, 0.16), "Mat_Engine_Alu"),
        mk.box((0.0, -0.80, -0.08), (0.22, 0.92, 0.16), "Mat_Engine_Alu"),
        mk.tube((0.0, -0.18, 0.0), (0.0, -0.33, 0.0), 0.065, 16, "Mat_Engine_Alu"),
        mk.box((0.0, -0.35, 0.03), (0.20, 0.06, 0.20), "Mat_Engine_Alu"),
        mk.box((0.0, -1.33, 0.10), (0.22, 0.04, 0.24), "Mat_Engine_Alu"),
    ])
    case.smooth_angle = 25.0
    static("Engine_Crankcase", "Engine_Bay", case)
    static("Engine_Bearers", "Engine_Bay",
           merge([mk.obox((sx * 0.16, -0.30, 0.0), (sx * 0.16, -1.40, 0.0), 0.04, 0.06, "Mat_Steel_Dark")
                  for sx in (-1.0, 1.0)]))

    # six separate steel cylinders with welded water jackets; heads with the exposed valve gear
    cyls = []
    for i in range(6):
        y = cyl_y(i)
        prof = [(0.052, 0.15), (0.068, 0.16), (CYL_R, 0.20), (CYL_R, 0.50), (0.068, 0.54),
                (0.050, 0.575), (0.030, CYL_TOP), (0.001, CYL_TOP)]
        cyls.append(mk.lathe(prof, (0.0, y, 0.0), (0, 0, 1), 20, "Mat_Engine_Steel", hint=(1, 0, 0)))
        for zr in (0.24, 0.44):
            cyls.append(mk.torus((0.0, y, zr), (0, 0, 1), CYL_R, 0.005, 20, 4, "Mat_Engine_Steel"))
        for sx in (-1.0, 1.0):  # two plugs (dual ignition), one each side
            cyls.append(mk.tube((sx * 0.05, y + 0.03, 0.47), (sx * 0.095, y + 0.03, 0.49), 0.010, 6, "Mat_Brass"))
            cyls.append(mk.tube((sx * 0.095, y + 0.03, 0.49), (sx * 0.110, y + 0.03, 0.495), 0.006, 6, "Mat_Black"))
        # exhaust port boss (right) and inlet port boss (left)
        cyls.append(mk.tube((0.04, y, 0.535), (0.075, y, 0.535), 0.026, 10, "Mat_Engine_Steel"))
        cyls.append(mk.tube((-0.04, y - 0.01, 0.50), (-0.075, y - 0.01, 0.50), 0.024, 10, "Mat_Engine_Steel"))
    cylm = merge(cyls)
    cylm.smooth_angle = 40.0
    static("Engine_Cylinders", "Engine_Bay", cylm)

    # overhead camshaft housing, rocker arms, valve springs, rocker covers [plan side view: six
    # rocker bumps; photo 05: valve gear open at the top]
    vg = [mk.tube((0.0, -0.36, 0.615), (0.0, -1.33, 0.615), 0.020, 10, "Mat_Engine_Alu"),
          mk.tube((0.0, -1.33, 0.615), (0.0, -1.36, 0.25), 0.018, 8, "Mat_Engine_Alu"),
          mk.tube((0.0, -0.33, 0.615), (0.0, -0.36, 0.615), 0.030, 10, "Mat_Engine_Alu")]
    for i in range(6):
        y = cyl_y(i)
        for dy in (0.035, -0.035):
            vg.append(mk.tube((0.0, y + dy, CYL_TOP), (0.0, y + dy, 0.612), 0.012, 8, "Mat_Steel"))  # spring
            vg.append(mk.obox((-0.045, y + dy, 0.628), (0.045, y + dy, 0.628), 0.014, 0.014, "Mat_Engine_Steel"))
        vg.append(mk.box((0.0, y, 0.640), (0.07, 0.11, 0.030), "Mat_Engine_Alu"))  # rocker cover
        vg.append(mk.sphere((0.0, y, ROCKER_Z - 0.01), 0.018, 10, 6, "Mat_Engine_Alu", scale=(1.6, 2.4, 0.7)))
    vgm = merge(vg)
    static("Engine_Valve_Gear", "Engine_Bay", vgm)

    # water: outlet pipes along the heads to the radiator header, pump below [booklet 14]
    wp = [mk.tube((-0.04, -0.40, 0.56), (-0.04, -1.28, 0.56), 0.018, 10, "Mat_Copper")]
    for i in range(6):
        wp.append(mk.tube((-0.04, cyl_y(i), 0.545), (-0.04, cyl_y(i), 0.56), 0.012, 6, "Mat_Copper"))
    wp.append(mk.polytube([(-0.04, -0.40, 0.56), (-0.03, -0.32, 0.53), (-0.02, -0.29, 0.46)], 0.018, 8,
                          "Mat_Copper"))
    wp.append(mk.polytube([(0.0, -1.30, -0.10), (0.10, -1.10, -0.12), (0.14, -0.50, -0.12),
                           (0.10, -0.30, -0.06)], 0.020, 8, "Mat_Black"))
    wp.append(mk.tube((0.0, -1.36, -0.10), (0.0, -1.42, -0.10), 0.04, 12, "Mat_Engine_Alu"))
    static("Engine_Water_Pipes", "Engine_Bay", merge(wp))

    # induction on the left side: carburettor and two three-branch manifolds
    ind = [mk.box((-0.20, -0.86, -0.02), (0.09, 0.14, 0.16), "Mat_Engine_Alu")]
    for i0 in (0, 3):
        ya, yb = cyl_y(i0), cyl_y(i0 + 2)
        ym = (ya + yb) / 2
        ind.append(mk.tube((-0.10, ya, 0.48), (-0.10, yb, 0.48), 0.020, 10, "Mat_Engine_Alu"))
        for i in range(i0, i0 + 3):
            ind.append(mk.tube((-0.10, cyl_y(i) - 0.01, 0.48), (-0.07, cyl_y(i) - 0.01, 0.50), 0.016, 8,
                               "Mat_Engine_Alu"))
        ind.append(mk.polytube([(-0.10, ym, 0.48), (-0.15, ym, 0.34), (-0.19, ym, 0.18),
                                (-0.20, -0.86, 0.06)], 0.019, 8, "Mat_Engine_Alu"))
    static("Engine_Intake", "Engine_Bay", merge(ind))

    # two Bosch magnetos at the rear with the ignition leads to the plugs
    mags, leads = [], []
    for sx in (-1.0, 1.0):
        mags.append(mk.box((sx * 0.10, -1.40, 0.24), (0.07, 0.12, 0.09), "Mat_Black"))
        mags.append(mk.tube((sx * 0.10, -1.40, 0.285), (sx * 0.10, -1.40, 0.30), 0.03, 12, "Mat_Brass"))
        for i in range(6):
            leads.append(mk.polytube([(sx * 0.10, -1.40, 0.30), (sx * 0.09, -1.30, 0.40),
                                      (sx * 0.12, cyl_y(i) + 0.03, 0.50), (sx * 0.110, cyl_y(i) + 0.03, 0.495)],
                                     0.003, 4, "Mat_Black"))
    static("Engine_Magnetos", "Engine_Bay", merge(mags + leads))

    # exhaust: six stubs from the right of the heads over the cowl into the collector along the
    # right side, outlet aft and down [booklet 30: six-stub collector]
    ex = [mk.polytube(exhaust_stub(i), 0.022, 10, "Mat_Exhaust") for i in range(6)]
    y0, y5 = cyl_y(0), cyl_y(5)
    xc = fus_hw(0.9) + 0.055
    coll = [(xc, y0 + 0.06, 0.43), (xc, y0, 0.43)] + [(xc, lerp(y0, y5, k / 6), 0.43 - 0.02 * k / 6)
                                                       for k in range(1, 7)]
    tail = [(xc, y5 - 0.12, 0.40), (xc + 0.02, y5 - 0.24, 0.33), (xc + 0.04, y5 - 0.30, 0.24)]
    ex.append(mk.polytube(coll + tail, 0.040, 12, "Mat_Exhaust"))
    static("Exhaust", "Engine_Bay", merge(ex))
    MUST["exhaust_end"] = tail[-1]

    # radiator core with the header tank, behind the front shell [plan front + side view]
    rad = merge([
        mk.box((0.0, -FUS_S0 - 0.055, 0.23), (0.60, 0.09, 0.34), "Mat_Radiator_Core"),
        mk.box((0.0, -FUS_S0 - 0.07, 0.455), (0.34, 0.08, 0.08), "Mat_Brass"),
        mk.polytube([(0.0, -0.30, 0.42), (0.0, -0.33, 0.45), (-0.02, -0.29, 0.46)], 0.022, 8, "Mat_Copper"),
        mk.polytube([(0.0, -0.30, 0.07), (0.05, -0.30, -0.02), (0.10, -0.30, -0.06)], 0.020, 8, "Mat_Black"),
    ])
    static("Radiator", "Engine_Bay", rad)
    # shutter slats in the face opening, each turning about its own vertical axis [owner request;
    # the plans show the face hatched only: verify]
    n_sl = 8
    w_sl = 0.60 / n_sl
    for k in range(n_sl):
        x = -0.30 + w_sl * (k + 0.5)
        o = (x, -FUS_S0 + 0.010, 0.23)
        slat = mk.obox((x, o[1], 0.065), (x, o[1], 0.395), w_sl * 0.92, 0.004, "Mat_Olive", up=(0, 1, 0))
        pivot(f"Radiator_Shutter_{k + 1}", "Exterior", o, slat,
              hinge_axes=hinge_frame((0.0, 0.0, 1.0), (1.0, 0.0, 0.0)),
              extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 80.0, "rest": 0.0,
                                  "kind": "shutter", "driven_by": "Ctl_Radiator_Shutter",
                                  "positive": "opening"}})

    # two LMG 08/15 "Spandau" on the top deck: receiver, perforated jacket, muzzle, feed, sights
    # [booklet 45-51, plan side + top view]
    for side, sx in (("R", 1.0), ("L", -1.0)):
        gx = sx * GUN_X
        m0, r1 = GUN_S
        rec_s0 = 1.86
        parts = [mk.box((gx, -(rec_s0 + r1) / 2, GUN_Z + 0.005), (0.10, r1 - rec_s0, 0.12), "Mat_Gun_Steel"),
                 mk.box((gx, -r1 + 0.03, GUN_Z + 0.03), (0.06, 0.06, 0.05), "Mat_Gun_Steel")]
        # perforated jacket: tube with rows of slots (dark bands imitate the cooling holes)
        jl = rec_s0 - m0 - 0.03
        parts.append(mk.tube((gx, -m0 - 0.03, GUN_Z), (gx, -rec_s0, GUN_Z), 0.026, 16, "Mat_Gun_Steel"))
        for k in range(9):
            s = m0 + 0.06 + jl * (k + 0.5) / 9.5
            parts.append(mk.torus((gx, -s, GUN_Z), (0, 1, 0), 0.026, 0.0035, 16, 4, "Mat_Black"))
        parts.append(mk.tube((gx, -m0, GUN_Z), (gx, -m0 - 0.03, GUN_Z), 0.018, 12, "Mat_Gun_Steel"))
        parts.append(mk.tube((gx, -m0 + 0.004, GUN_Z), (gx, -m0, GUN_Z), 0.008, 8, "Mat_Black"))
        # mounts on the deck, belt feed chute down into the deck slot, empty-belt chute
        for s in (1.95, 2.35):
            zd = fus_z_at(s, gx, True)
            parts.append(mk.box((gx, -s, (zd + GUN_Z - 0.055) / 2), (0.05, 0.04, GUN_Z - 0.055 - zd + 0.01),
                                "Mat_Steel_Dark"))
        fx = gx + 0.035
        parts.append(mk.box((fx + 0.03, -2.05, GUN_Z - 0.01), (0.03, 0.10, 0.03), "Mat_Steel_Dark"))
        parts.append(mk.polytube([(fx + 0.03, -2.05, GUN_Z - 0.02), (fx, -2.05, fus_z_at(2.05, fx, True) + 0.01),
                                  (fx, -2.05, fus_z_at(2.05, fx, True) - 0.08)], 0.012, 6, "Mat_Steel_Dark"))
        g = merge(parts)
        static(f"Gun_{side}", "Exterior", g)
        point(f"Pt_Muzzle_{side}", (gx, -m0 + 0.004, GUN_Z))
        # sights: front post on the jacket, rear notch on the receiver (booklet 48)
        sight = merge([
            mk.box((gx, -m0 - 0.08, GUN_Z + 0.040), (0.004, 0.012, 0.03), "Mat_Gun_Steel"),
            mk.sphere((gx, -m0 - 0.08, GUN_Z + 0.056), 0.004, 8, 6, "Mat_Brass"),
            mk.box((gx, -2.30, GUN_Z + 0.080), (0.03, 0.006, 0.03), "Mat_Gun_Steel"),
        ])
        static(f"Sight_{side}", "Exterior", sight)
    MUST["sight_line"] = ((GUN_X, -GUN_S[0] - 0.08, GUN_Z + 0.056), (GUN_X, -2.30, GUN_Z + 0.085))

    # propeller: two-blade laminated wood (booklet 88-91), boss with front plate and bolts
    R = PROP_DIAMETER / 2
    pitch = 2.30
    st = [0.08, 0.13, 0.20, 0.30, 0.45, 0.60, 0.75, 0.86, 0.94, 0.98, 1.0]
    chord = [0.11, 0.13, 0.17, 0.21, 0.23, 0.22, 0.195, 0.16, 0.12, 0.07, 0.016]
    thick = [0.09, 0.085, 0.065, 0.045, 0.032, 0.025, 0.019, 0.015, 0.011, 0.008, 0.004]
    rings = []
    for s, c, t in zip(st, chord, thick):
        r = s * R
        beta = math.atan2(pitch, 2 * math.pi * max(r, 0.12))
        ring = []
        n = 12
        for k in range(2 * n):
            a = 2 * math.pi * k / (2 * n)
            cx, ty = 0.5 * c * math.cos(a), 0.5 * t * math.sin(a) * (0.8 + 0.2 * math.cos(a))
            ring.append((cx * math.cos(beta) - ty * math.sin(beta),
                         cx * math.sin(beta) + ty * math.cos(beta), r))
        rings.append(ring)
    blade = mk.loft(rings, "Mat_Wood_Prop", cap_start=True, cap_end=True)
    blade.smooth_angle = 60.0
    blade2 = blade.copy().rotate((0, 1, 0), 180.0)
    hub = merge([
        mk.tube((0, -0.070, 0), (0, 0.060, 0), 0.095, 24, "Mat_Wood_Prop"),
        mk.tube((0, 0.060, 0), (0, 0.072, 0), 0.085, 24, "Mat_Brass"),
        mk.tube((0, -0.082, 0), (0, -0.070, 0), 0.085, 24, "Mat_Brass"),
        mk.lathe([(0.05, 0.072), (0.045, 0.085), (0.03, 0.094), (0.001, 0.098)], (0, 0, 0), (0, 1, 0), 20,
                 "Mat_Brass"),
    ])
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        p = (0.066 * math.sin(a), 0.072, 0.066 * math.cos(a))
        hub.add(mk.tube(p, mk.vadd(p, (0, 0.010, 0)), 0.008, 6, "Mat_Steel"))
    po = (0.0, -0.098, 0.0)
    prop = merge([blade, blade2, hub]).rotate((0, 1, 0), 90.0).translate(po)
    spin = {"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin",
                        "positive": "cw_from_pilot"}}
    pivot("Prop_1", "Exterior", po, prop, extras=spin)
    dsc = mk.disc(po, (0, 1, 0), R, 48, "Mat_Prop_Disc")
    dsc.add(mk.disc(po, (0, -1, 0), R, 48, "Mat_Prop_Disc"))
    node("Prop_1_Disc", "Prop_1", "mesh", origin=po, mesh=dsc, hidden=True, lod=False,
         keep_normals=True)
    point("Pt_Thrust_1", po)
    point("Pt_Exhaust_1", MUST["exhaust_end"])


def build_points():
    point("Pt_Eye", EYE)
    point("Pt_Head_Pivot", (EYE[0], EYE[1] - 0.09, EYE[2] - 0.10))
    point("Pt_Cam_Chase", (0.0, -14.0, 2.8))
    point("Pt_Cam_Tail", (0.0, -7.6, 1.4))
    point("Pt_Cam_Wing_R", (3.9, -1.4, UP_LE_Z + 0.30))
    point("Pt_Cam_Wing_L", (-3.9, -1.4, UP_LE_Z + 0.30))


def build():
    """Fill the registries. MUST['uv'] / MUST['uv_dials'] (atlas rectangles) must be set first."""
    for k in ("uv", "uv_dials"):
        if k not in MUST:
            raise ValueError(f"geom.build: MUST['{k}'] (texture atlas rectangles) is not set")
    node("Aircraft", None)
    for g in ("Exterior", "Cockpit", "Engine_Bay"):
        node(g, "Aircraft")
    build_fuselage()
    build_wings()
    build_tail()
    build_struts()
    build_gear()
    build_engine()
    build_points()
    import cockpit

    cockpit.build_cockpit()

    # mass budget: kg per item; cg and box measured from the named nodes unless given.
    # centreline=True: the item's small lateral offset (exhaust on the right, intake on the left)
    # is neglected so that the mirror plane stays x = 0; build.py reports the neglected offset.
    # Empty 650 kg [plan, booklet, Mercedes aircraft]; every split below is ASSUMED (README).
    B = MASS_BUDGET
    B.append(dict(part="engine_mercedes_d3a_dry", kg=290.0,
                  nodes=["Engine_Crankcase", "Engine_Cylinders", "Engine_Valve_Gear", "Engine_Intake",
                         "Engine_Magnetos", "Engine_Water_Pipes"], centreline=True))
    B.append(dict(part="propeller", kg=15.0, nodes=["Prop_1_Mesh"]))
    B.append(dict(part="radiator_and_water", kg=35.0, nodes=["Radiator", "Radiator_Shell"], centreline=True))
    B.append(dict(part="exhaust_bearers_cowl", kg=22.0,
                  nodes=["Exhaust", "Engine_Bearers", "Cowl_Front", "Cowl_Top", "Cowl_Belly",
                         "Cowl_Side_L", "Cowl_Side_R"], centreline=True))
    # steel-tube fuselage: its mass sits near the engine and cockpit, not at the skin's surface
    # centroid (s 3.6); station 2.6 puts the reference CG at about 33 % MAC (owner, 2026-12-09)
    B.append(dict(part="fuselage_structure", kg=98.0, nodes=["Fuselage"], station=2.6))
    B.append(dict(part="upper_wing_ailerons", kg=55.0,
                  nodes=["Wing_Upper_L", "Wing_Upper_R", "Aileron_Upper_L_Mesh", "Aileron_Upper_R_Mesh"]))
    B.append(dict(part="lower_wing", kg=30.0, nodes=["Wing_Lower_L", "Wing_Lower_R"]))
    B.append(dict(part="struts_cabane", kg=12.0,
                  nodes=["Strut_Interplane_L", "Strut_Interplane_R", "Cabane_L", "Cabane_R"]))
    B.append(dict(part="tailplane_elevators", kg=8.0,
                  nodes=["Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh"]))
    B.append(dict(part="fin_rudder", kg=4.0, nodes=["Stab_V", "Rudder_Mesh"]))
    B.append(dict(part="undercarriage", kg=30.0,
                  nodes=["Gear_Legs_L", "Gear_Legs_R", "Axle_Wing", "Gear_Axle_Mesh",
                         "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh"]))
    B.append(dict(part="tail_skid", kg=3.0, nodes=["Tail_Skid_Mesh", "Tail_Skid_Mount"]))
    B.append(dict(part="fuel_tank_empty", kg=8.0, nodes=["Fuel_Tank"], centreline=True))
    B.append(dict(part="guns_2x_lmg08_15", kg=28.0, nodes=["Gun_L", "Gun_R"]))
    B.append(dict(part="seat_controls_instruments", kg=12.0,
                  nodes=["Seat", "Ctl_Stick_Mesh", "Instrument_Panel"], centreline=True))
    MUST["empty_parts"] = len(B)
    B.append(dict(part="pilot", kg=80.0, cg=(0.0, -2.86, -0.02), size=(0.45, 0.60, 0.95)))
    B.append(dict(part="fuel_66_l", kg=48.0, nodes=["Fuel_Tank"], centreline=True))
    B.append(dict(part="oil_10_l", kg=9.0, cg=(0.0, -0.85, -0.14), size=(0.22, 0.5, 0.08)))
    B.append(dict(part="ammunition_2x500", kg=25.0, cg=(0.0, -1.90, -0.12), size=(0.4, 0.3, 0.25)))

    # collision primitives, measured from these nodes by build.py
    C = COLLIDERS
    C.append(dict(name="COL_Fuselage_capsule", shape="capsule", nodes=["Fuselage", "Cowl_Belly", "Cowl_Top"]))
    C.append(dict(name="COL_Wing_Upper_R_box", shape="box", nodes=["Wing_Upper_R", "Aileron_Upper_R_Mesh"]))
    C.append(dict(name="COL_Wing_Upper_L_box", shape="box", nodes=["Wing_Upper_L", "Aileron_Upper_L_Mesh"]))
    C.append(dict(name="COL_Wing_Lower_R_box", shape="box", nodes=["Wing_Lower_R"]))
    C.append(dict(name="COL_Wing_Lower_L_box", shape="box", nodes=["Wing_Lower_L"]))
    C.append(dict(name="COL_StabH_box", shape="box",
                  nodes=["Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh"]))
    C.append(dict(name="COL_StabV_box", shape="box", nodes=["Stab_V", "Rudder_Mesh"]))
    # the engine and what is in front of it; the propeller is a part of its own
    C.append(dict(name="COL_Nose_box", shape="box",
                  nodes=["Cowl_Front", "Radiator", "Engine_Crankcase", "Engine_Cylinders"]))
    C.append(dict(name="COL_Gear_box", shape="box",
                  nodes=["Gear_Legs_L", "Gear_Legs_R", "Axle_Wing", "Gear_Axle_Mesh",
                         "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh"]))
    return NODES
