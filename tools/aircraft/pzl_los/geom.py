"""PZL.37B Łoś II, Polish Air Force 1939: geometry of the aircraft.

build() fills the registries below. Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the tip of the glazed nose, Z = 0 on the propeller shafts (thrust line),
    X = 0 on the centreline. A station s (metres aft of the datum) is y = -s.
build.py later re-bases everything to the centre of mass.

Calibration [plan] (README "Calibration"): the three-view is A. A. Mroczek's drawing in
Modelarz 9/1958 (reference/three_view_pzl37b_modelarz_1958_mroczek.jpg). The side view, the half
wing seen from below and the fuselage / nacelle sections share one scale: nose glazing tip
(x 78 px) .. rudder trailing edge (x 1135 px) = 12.92 m -> 81.9 px/m, checked on the 0.78 m
wheel and on the section heights, which equal the side-view depths at their stations. The plan
view of the wing is drawn under the side view with the same horizontal coordinate, so plan
x pixels are fuselage stations too. S() and Z() below convert the pixel readings.
"""

import math

from lib import meshkit as mk
from lib.meshkit import Mesh, interp, lerp, merge

AIRCRAFT_ID = "pzl_los"
AIRCRAFT_NAME = "PZL.37B Łoś II, Polish Air Force 1939"
SCHEMA = 1

IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

PX_PER_M = 81.9
X0_PX, Z0_PX = 78.0, 192.0  # nose glazing tip; propeller axis in the side view


def S(xp):
    """Side / plan view x pixel -> station (m aft of the nose tip)."""
    return (xp - X0_PX) / PX_PER_M


def Z(yp):
    """Side view y pixel (down) -> height above the thrust line (m)."""
    return (Z0_PX - yp) / PX_PER_M


# ----------------------------------------------------------------------------------------------
# Dimensions [web] pl/en Wikipedia, polot.net data table, 1939.pl
# ----------------------------------------------------------------------------------------------
LENGTH = 12.92
SPAN = 17.93
WING_AREA_REF = 53.5
HEIGHT_PROP_UP = 4.25  # pl.wikipedia infobox; the drawing's 3-point attitude gives the same
MAX_TAKEOFF_KG = 9120.0
EMPTY_KG = 4935.0

# wing [plan: bottom view of the right half wing, side view]
HALF = SPAN / 2
WING_ROOT_X = 0.40  # the wing skin starts just inside the fuselage side
CS_HALF = 3.20  # centre section (no dihedral) out to just outboard of the nacelle
DIHEDRAL = 5.5  # deg, outer panels [ASSUMED: photographs only, README "Open points"]
INCIDENCE = 1.5  # deg at the root [side view root chord line, +- 1 deg]
WASHOUT = 2.0  # deg, root -> tip, linear over the outer panel [ASSUMED]
REF_C = 0.40  # twist / incidence axis (chord fraction)
Z_REF = 0.07  # chord line height at REF_C at the root [side view: upper 0.45, lower -0.17]
TC = [(0.0, 0.175), (CS_HALF, 0.160), (HALF, 0.100)]  # thickness/chord [side view, section CC]
AF_M, AF_P = 0.020, 0.40  # camber; "laminar" JD 12/P-37 section: max thickness near 40 % chord
AF_WARP = math.log(0.30) / math.log(0.40)  # moves the NACA 4-digit 30 % maximum to 40 %
LE_PX_ROOT, LE_PX_PER_M = 312.0, 4.9  # leading edge in plan [plan: 312 px at 2.55 m .. 342 px]
TE_PX_ROOT, TE_PX_PER_M = 600.0, 6.5  # trailing edge, straight part [plan 600 px .. 575 px]
SWEEP_X0 = 2.55  # the centre section has a rectangular planform out to the nacelle
TE_ELL_X0, TE_ELL_B = 6.00, 1.32  # elliptic trailing edge from here; recess at the tip [plan]
LE_ELL_X0 = 8.45  # leading-edge tip curve [plan: tip apex at 450 px]
TIP_ROUND = 0.30  # thickness closes like sqrt(1 - u^2) over the last metres
AIL_X = (5.60, 8.45)  # ailerons [plan: aileron band 300..540 px from the tip]
AIL_C = 0.75
SLAT_X = (5.60, 7.00, 8.45)  # two-section automatic slats ahead of the ailerons [web, plan]
SLAT_C = 0.15
FLAP_IN_X = (0.62, 1.78)  # split flaps: centre section (fuselage .. nacelle)
FLAP_OUT_X = (3.22, 5.56)  # outer panel (nacelle .. aileron)
FLAP_C = 0.76
HINGE_GAP = 0.010

# fuselage [plan side view; sections AA..FF]: (x px, y px) of the top and bottom outline
FUS_TOP_PX = [(78, 165), (79, 150), (81, 138), (85, 129), (95, 124), (110, 118), (130, 108),
              (150, 100), (170, 96), (190, 93), (210, 91), (238, 90), (246, 84), (254, 76),
              (262, 70), (272, 66), (290, 64.5), (350, 64), (400, 64), (450, 66), (500, 68),
              (550, 72), (580, 76), (595, 79), (612, 79), (620, 84), (626, 96), (632, 105),
              (640, 108), (652, 106), (670, 103), (715, 104), (760, 107), (800, 110.6),
              (900, 120), (950, 131), (1000, 146), (1050, 155), (1085, 159), (1100, 161)]
FUS_BOT_PX = [(78, 165), (79, 180), (81, 190), (85, 198), (95, 204), (105, 206), (120, 213),
              (140, 220), (160, 224), (175, 226), (190, 229), (205, 231), (300, 229.5),
              (420, 228), (560, 224), (760, 213), (900, 199), (950, 190), (1000, 178),
              (1050, 169), (1085, 163), (1100, 161)]
FUS_ZT = [(S(x), Z(y)) for x, y in FUS_TOP_PX]
FUS_ZB = [(S(x), Z(y)) for x, y in FUS_BOT_PX]
FUS_S0, FUS_S1 = 0.0, S(1100)

# Section shape: half width = W(s) * e(eta) * g(s, eta), eta = 0 at the keel .. 1 at the top,
# e = the ellipse. g is read off the drawn sections (README "Sections"): CC (pilot) is full at the
# bottom and narrows to the cabin roof, DD (upper gunner) is a pear with the hood on top.
ETA = [0.0, 0.015, 0.04, 0.06, 0.10, 0.15, 0.20, 0.24, 0.30, 0.36, 0.42, 0.48, 0.54, 0.60, 0.66,
       0.72, 0.77, 0.80, 0.83, 0.87, 0.91, 0.95, 0.98, 1.0]
G_ELL = [(0.0, 1.0), (1.0, 1.0)]
G_CC = [(0.0, 1.35), (0.10, 1.38), (0.20, 1.20), (0.40, 1.02), (0.55, 0.98), (0.73, 0.95),
        (0.85, 0.98), (1.0, 1.05)]
G_DD = [(0.0, 1.12), (0.12, 1.17), (0.25, 1.10), (0.41, 1.02), (0.575, 0.86), (0.69, 0.73),
        (0.80, 0.61), (0.92, 0.56), (1.0, 0.58)]
G_AFT = [(0.0, 1.12), (0.30, 1.05), (0.60, 0.95), (1.0, 0.90)]
# keys: (x px, maximum half width W in m, g table); AA 125 px, BB 212, CC 385, DD 588, EE 775,
# FF 960 [section widths 50 / 74 / 86 / 84 / 70 / 50 px]
FUS_KEYS = [(78, 0.0, G_ELL), (80, 0.10, G_ELL), (83, 0.17, G_ELL), (88, 0.22, G_ELL),
            (95, 0.26, G_ELL), (110, 0.29, G_ELL), (125, 0.305, G_ELL), (212, 0.452, G_ELL),
            (240, 0.47, G_ELL), (300, 0.51, G_CC), (385, 0.525, G_CC), (540, 0.52, G_CC),
            (588, 0.513, G_DD), (630, 0.50, G_DD), (650, 0.49, G_AFT), (775, 0.427, G_ELL),
            (960, 0.305, G_ELL), (1050, 0.16, G_ELL), (1100, 0.0, G_ELL)]
PAINT_ETA = 0.42  # khaki above, light blue below (the drawing's dashed line runs at the wing)

# glazing and doors in the fuselage skin (station range, eta range)
NOSE_GLASS = (0.0, S(210), 0.30, 1.0)  # commander's cage [side view frames end at 215 px]
AIMING_WINDOW = (0.36, 0.78, 0.0, 0.10)  # bomb-aiming window under the nose [front photo]
CANOPY = (S(240), S(350), 0.83, 1.0)  # pilot's "limousine", blue-tinted Plexiglas [drawing note]
WINDSCREEN_S = S(256)
HOOD = (S(595), S(632), 0.80, 1.0)  # upper rear gunner's hood
GONDOLA_WIN = (S(745), S(820), 0.06, 0.24)  # radio operator / lower gunner's windows
BOMB_BAYS = {"Fwd": (S(425), S(490)), "Aft": (S(520), S(600))}  # [side view door outlines]
BOMB_DOOR_ETA = 0.10

# tail [side view; tailplane span ASSUMED, README "Open points"]
STAB_HALF = 3.00  # fins on the tailplane tips
STAB_Z = Z(155)
STAB_LE = (S(933), 11.15)  # root, at the fin
STAB_TE = 12.85
ELEV_HINGE_S = 11.95
STAB_TC = 0.10
TRIM_X = (0.50, 1.50)
TRIM_HINGE_S = 12.67
FIN_X = STAB_HALF
FIN_LE_PX = [(182, 1040), (178, 1005), (172, 998), (160, 1000), (140, 1008), (100, 1018),
             (60, 1027), (35, 1036), (18, 1046), (13, 1056)]  # (y px, x px)
FIN_TE_PX = [(182, 1040), (180, 1080), (178, 1100), (170, 1118), (160, 1126), (150, 1128),
             (135, 1127), (115, 1124), (83, 1117), (45, 1108), (27, 1097), (18, 1082),
             (14, 1068), (13, 1056)]
RUD_HINGE_S = S(1065)
RUD_Z = (Z(162), Z(22))
FIN_TC = 0.085

# nacelles, engines, propellers [side view, NN / OO sections, photos]
NAC_X = 2.50  # track 5.0 m with one leg per nacelle [web]
PROP_S = S(211)
PROP_DIAMETER = 3.50  # [web] Hamilton Standard 3-blade
COWL_R = 0.74  # Pegasus XX 1.404 m + cowl [web; the drawing's cowl is 1.2 m, README "Deviations"]
COWL_S = (1.74, 2.58)

# undercarriage [web: 775 x 240 mm Stomil twin wheels; photos]
WHEEL_R = 0.3875
TYRE_W = 0.24
GEAR_HINGE = (NAC_X, -2.95, -0.32)
AXLE = (NAC_X, -3.05, -1.85)
AXLE_TRAVEL = 0.15
TAIL_WHEEL_R = 0.12
TAIL_WHEEL_C = (0.0, -S(997), Z(211))
TAIL_FORK_TOP = (0.0, -11.12, -0.02)

# crew eye points
EYE_PILOT = (-0.10, -2.62, 1.30)
EYE_COMMANDER = (0.0, -0.95, 0.42)
EYE_GUNNER = (0.0, -6.42, 1.18)
EYE_RADIO = (0.0, -8.40, 0.35)

MUST = {}  # numbers that other modules read back (filled by build())

# ----------------------------------------------------------------------------------------------
# Registries
# ----------------------------------------------------------------------------------------------
NODES = {}  # name -> dict(parent, kind, origin, axes, mesh, extras, lod, mods, hidden)
MASS_BUDGET = []  # dict(part, kg, nodes=[...]) or dict(part, kg, cg=(..), size=(..))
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


def door_frame(h, t):
    """Hinge frame for a door whose free edge points along t: positive rotation swings it down."""
    if mk.vcross(h, t)[2] > 0:
        h = mk.vmul(h, -1.0)
    return hinge_frame(h, t)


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


def smooth_outline(pts, i0, i1, sub=4):
    """pts with a Catmull-Rom curve through pts[i0..i1] (sub points per span)."""
    out = list(pts[:i0])
    for i in range(i0, i1):
        p0, p1, p2, p3 = pts[max(i - 1, i0)], pts[i], pts[i + 1], pts[min(i + 2, i1)]
        for k in range(sub):
            s = k / sub
            out.append(tuple(0.5 * (2 * b + (-a + c) * s + (2 * a - 5 * b + 4 * c - d) * s * s
                                    + (-a + 3 * b - 3 * c + d) * s ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + list(pts[i1:])


def _yt(c):
    """NACA 4-digit half thickness for unit thickness (max 0.5 at 30 % chord)."""
    c = min(max(c, 0.0), 1.0)
    return 5 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3
                - 0.1015 * c ** 4)


def _yt_laminar(c):
    """Same section with the maximum thickness moved to 40 % chord (JD 12/P-37 "laminar")."""
    return _yt(min(max(c, 0.0), 1.0) ** AF_WARP)


def _camber(c, m=AF_M, p=AF_P):
    if c < p:
        return m / p ** 2 * (2 * p * c - c * c)
    return m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * c - c * c)


# ----------------------------------------------------------------------------------------------
# Wing
# ----------------------------------------------------------------------------------------------
def _ell(x, x0, x1):
    """0 at x0 rising to 1 at x1 along a quarter ellipse (1 - sqrt(1 - u^2))."""
    if x <= x0:
        return 0.0
    u = min((x - x0) / (x1 - x0), 1.0)
    return 1.0 - math.sqrt(max(1.0 - u * u, 0.0))


def wing_le(x):
    """Leading-edge station at span |x|."""
    ax = abs(x)
    lin = S(LE_PX_ROOT + LE_PX_PER_M * max(ax - SWEEP_X0, 0.0))
    apex = S(TE_PX_ROOT - TE_PX_PER_M * (HALF - SWEEP_X0)) - TE_ELL_B
    lin_tip = S(LE_PX_ROOT + LE_PX_PER_M * (HALF - SWEEP_X0))
    return lin + (apex - lin_tip) * _ell(ax, LE_ELL_X0, HALF)


def wing_te(x):
    ax = abs(x)
    lin = S(TE_PX_ROOT - TE_PX_PER_M * max(ax - SWEEP_X0, 0.0))
    return lin - TE_ELL_B * _ell(ax, TE_ELL_X0, HALF)


def wing_tc(x):
    return interp(abs(x), TC)


def _tip_k(ax):
    x0 = HALF - TIP_ROUND
    if ax <= x0:
        return 1.0
    u = min((ax - x0) / TIP_ROUND, 1.0)
    return math.sqrt(max(1.0 - u * u, 0.0))


def wing_twist(x):
    ax = abs(x)
    return INCIDENCE - WASHOUT * max(ax - CS_HALF, 0.0) / (HALF - CS_HALF)


def wing_ref_z(x):
    return Z_REF + max(abs(x) - CS_HALF, 0.0) * math.tan(math.radians(DIHEDRAL))


def wing_pt(x, c, upper, dz=0.0):
    """Point of the wing at span x, chord fraction c (0 = LE) on the upper/lower surface."""
    ax = abs(x)
    le, te = wing_le(ax), wing_te(ax)
    chord = te - le
    s = le + c * chord
    t = wing_tc(ax) * _yt_laminar(c) * chord * _tip_k(ax)
    zc = _camber(c) * chord + (t if upper else -t)
    s_ref = le + REF_C * chord
    a = math.radians(wing_twist(ax))
    # rotate the section about the reference point (positive twist = leading edge up)
    ds = s - s_ref
    z = wing_ref_z(ax) + zc * math.cos(a) - ds * math.sin(a)
    s2 = s_ref + ds * math.cos(a) + zc * math.sin(a)
    return (x, -s2, z + dz)


def wing_surface_z(x, s, upper, dz=0.0):
    le, te = wing_le(x), wing_te(x)
    c = min(max((s - le) / (te - le), 0.0), 1.0)
    return wing_pt(x, c, upper, dz)[2]


def chord_line_z(x, s):
    return (wing_surface_z(x, s, True) + wing_surface_z(x, s, False)) / 2


N_AF = 30


def _cs(c0, c1, n=N_AF):
    return [c0 + (c1 - c0) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]


def _ring(x, c0, c1):
    cs = _cs(c0, c1)
    up = [wing_pt(x, c, True) for c in cs]
    lo = [wing_pt(x, c, False) for c in reversed(cs)]
    if c0 < 1e-9:
        lo[-1] = wing_pt(x, 0.0025, False)
    return up + lo


def _hinge_line(xa, xb, c):
    """Straight hinge between the chord fraction c points (mid thickness) at spans xa and xb."""
    def p(x):
        a, b = wing_pt(x, c, True), wing_pt(x, c, False)
        return (x, a[1], (a[2] + b[2]) / 2)
    return p(xa), p(xb)


def _c_on_line(x, a, b):
    """Chord fraction where the straight line a-b crosses span x."""
    t = (x - a[0]) / (b[0] - a[0])
    s = -lerp(a[1], b[1], t)
    return (s - wing_le(x)) / (wing_te(x) - wing_le(x))


def _tip_stations():
    x0 = LE_ELL_X0
    return [x0 + (HALF - x0) * math.sin(math.radians(a)) for a in (12, 24, 36, 47, 57, 66, 74,
                                                                  81, 86, 90)]


def wing_paint(c, n):
    return "Mat_Khaki" if c[2] >= chord_line_z(c[0], -c[1]) else "Mat_Under_Blue"


def build_wing():
    g = HINGE_GAP
    ail_a, ail_b = _hinge_line(AIL_X[0], AIL_X[1], AIL_C)
    MUST["ail_hinge"] = (ail_a, ail_b)
    inner = [WING_ROOT_X, 0.55, 0.75, 1.0, 1.3, 1.6, 1.9, 2.2, 2.55, 2.85, CS_HALF, 3.5, 3.9,
             4.3, 4.7, 5.1, AIL_X[0] - g]
    rings = [_ring(x, 0.0, 1.0) for x in inner]
    mid = [AIL_X[0] + g] + stations(AIL_X[0] + g, AIL_X[1] - g, 0.25)[1:-1] + [AIL_X[1] - g]
    for x in mid:
        rings.append(_ring(x, SLAT_C + g, _c_on_line(x, ail_a, ail_b) - g))
    tip = [AIL_X[1] + g] + _tip_stations()[1:]
    for x in tip:
        rings.append(_ring(x, 0.0, 1.0))
    w = paint(mk.weld(mk.loft(rings, None, cap_start=True)), wing_paint)
    w.smooth_angle, w.uv_axis = 40.0, 2
    static("Wing_R", "Exterior", w)
    static("Wing_L", "Exterior", w.mirrored_x())

    # ailerons (slotted, 28 deg up / 14 deg down [web])
    arings = [_ring(x, _c_on_line(x, ail_a, ail_b) + g, 1.0) for x in mid]
    ail = paint(mk.weld(mk.loft(arings, None, cap_start=True, cap_end=True)), wing_paint)
    ail.smooth_angle, ail.uv_axis = 40.0, 2
    h = mk.vsub(ail_b, ail_a)
    aft = (0.0, -1.0, 0.0)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a = (sx * ail_a[0], ail_a[1], ail_a[2])
        b = (sx * ail_b[0], ail_b[1], ail_b[2])
        hh = h if sx > 0 else (h[0], -h[1], -h[2])
        pivot(f"Aileron_{side}", "Exterior", a, ail if sx > 0 else ail.mirrored_x(),
              hinge_axes=hinge_frame(hh, aft))
        CONTROLS.append(dict(node=f"Aileron_{side}", kind="aileron", surface=f"Wing_{side}",
                             positive="trailing_edge_down", min_deg=-28.0, max_deg=14.0,
                             hinge=(a, b), command_sign=1.0 if sx > 0 else -1.0))

    # automatic slats, two sections per side
    for k, tag in enumerate(("Inner", "Outer")):
        x0, x1 = SLAT_X[k] + g, SLAT_X[k + 1] - g
        xs = stations(x0, x1, 0.22)
        srings = [_ring(x, 0.0, SLAT_C) for x in xs]
        sl = paint(mk.weld(mk.loft(srings, None, cap_start=True, cap_end=True)), wing_paint)
        sl.smooth_angle, sl.uv_axis = 40.0, 2
        for side, sx in (("R", 1.0), ("L", -1.0)):
            o = wing_pt(sx * (x0 + x1) / 2, SLAT_C, False)
            pivot(f"Slat_{tag}_{side}", "Exterior", o, sl if sx > 0 else sl.mirrored_x(),
                  extras={"control": {"axis": "Z", "unit": "m", "min": -0.12, "max": 0.0,
                                      "rest": 0.0, "kind": "slat_translation",
                                      "positive": "aft_retracted", "automatic": True}})

    # split flaps ("crocodile", 25 / 45 / 60 deg [web]): plates under the lower skin
    for tag, (x0, x1) in (("Inner", FLAP_IN_X), ("Outer", FLAP_OUT_X)):
        xs = stations(x0, x1, 0.25)
        cs = _cs(FLAP_C, 0.995, 10)

        def fp(x, c, dz):
            p = wing_pt(x, c, False, dz)
            return p

        top = [[fp(x, c, -0.004) for c in cs] for x in xs]
        bot = [[fp(x, c, -0.018 * (1.0 - (c - FLAP_C) / (1 - FLAP_C)) - 0.006) for c in cs]
               for x in xs]
        rings = [t + list(reversed(b)) for t, b in zip(top, bot)]
        fm = mk.loft(rings, "Mat_Under_Blue", cap_start=True, cap_end=True)
        fm.smooth_angle = 35.0
        ha = wing_pt(x0, FLAP_C, False, -0.004)
        hb = wing_pt(x1, FLAP_C, False, -0.004)
        hd = mk.vsub(hb, ha)
        for side, sx in (("R", 1.0), ("L", -1.0)):
            a = (sx * ha[0], ha[1], ha[2])
            b = (sx * hb[0], hb[1], hb[2])
            hh = hd if sx > 0 else (hd[0], -hd[1], -hd[2])
            name = f"Flap_{tag}_{side}"
            pivot(name, "Exterior", a, fm if sx > 0 else fm.mirrored_x(),
                  hinge_axes=hinge_frame(hh, aft))
            CONTROLS.append(dict(node=name, kind="flap", surface=f"Wing_{side}",
                                 positive="trailing_edge_down", min_deg=0.0, max_deg=60.0,
                                 hinge=(a, b), command_sign=1.0))

    # wing bomb cells in the centre section, 4 per side, 2 x 110 kg each [web]: door panels
    doors = []
    cells = [(0.62, 0.88), (0.92, 1.18), (1.22, 1.48), (1.52, 1.76)]  # ASSUMED positions
    for x0, x1 in cells:
        def fn(i, j, x0=x0, x1=x1):
            x = lerp(x0, x1, i)
            s = lerp(S(380), S(470), j)
            return (x, -s, wing_surface_z(x, s, False, -0.002))
        doors.append(mk.sheet(fn, 3, 6, "Mat_Under_Blue"))
    dm = merge(doors)
    dm.smooth_angle = 30.0
    static("Wing_Bomb_Cell_Doors_R", "Exterior", dm, keep_normals=True)
    static("Wing_Bomb_Cell_Doors_L", "Exterior", dm.mirrored_x(), keep_normals=True)
    bombs = []
    for x0, x1 in cells:
        xb = (x0 + x1) / 2
        s0 = S(386)
        zc = (wing_surface_z(xb, s0 + 0.5, True) + wing_surface_z(xb, s0 + 0.5, False)) / 2
        for dz in (-0.13, 0.13):  # two bombs stacked in each cell
            bombs.append(_bomb((xb, -s0, zc + dz), 1.05, 0.12))
    bm = merge(bombs)
    static("Wing_Bombs_R", "Exterior", bm)
    static("Wing_Bombs_L", "Exterior", bm.mirrored_x())
    MUST["wing_bomb_count"] = 2 * len(bombs)

    # chequerboards on both surfaces near the tips [plan: 390..487 px, 405..500 px from root]
    rect = MUST["uv"]["chequer_wing"]
    cx0, cx1 = HALF - (500 - 265) / PX_PER_M, HALF - (405 - 265) / PX_PER_M
    cs0, cs1 = S(390), S(487)

    def decal(upper, uv_rect, nu=10, nv=10):
        def fn(i, j):
            x = lerp(cx0, cx1, i if upper else j)
            s = lerp(cs1, cs0, j if upper else i)
            return (x, -s, wing_surface_z(x, s, upper, 0.004 if upper else -0.004))

        def uv(i, j):
            p = fn(i, j)
            return (lerp(uv_rect[0], uv_rect[2], (p[0] - cx0) / (cx1 - cx0)),
                    lerp(uv_rect[1], uv_rect[3], (-p[1] - cs1) / (cs0 - cs1)))
        return mk.sheet(fn, nu, nv, "Mat_Markings", uv)

    def flip(r):
        return (r[2], r[1], r[0], r[3])

    for side, sx in (("R", 1.0), ("L", -1.0)):
        rr = rect if sx > 0 else flip(rect)
        m = merge([decal(True, rr), decal(False, rr)])
        static(f"Wing_{side}_Markings", "Exterior", m if sx > 0 else m.mirrored_x(),
               keep_normals=True)

    # navigation lights at the tips (red port, green starboard), flare launcher in the right tip
    for side, sx, mat in (("R", 1.0, "Mat_Lamp_Green"), ("L", -1.0, "Mat_Lamp_Red")):
        p = wing_pt(sx * (HALF - 0.03), 0.35, True)
        static(f"Nav_Light_{side}", "Exterior", mk.sphere((p[0], p[1], p[2] - 0.02), 0.035, 10, 6,
                                                          mat))
    fl = wing_pt(HALF - 0.60, 0.55, False)
    static("Flare_Launcher", "Exterior", merge([
        mk.tube((fl[0], fl[1], fl[2] + 0.02), (fl[0], fl[1], fl[2] - 0.01), 0.05, 12,
                "Mat_Steel_Dark")]))
    # walkway on the right wing root only [web]
    ww = []
    for x0, x1 in ((0.50, 0.72),):
        def fn(i, j, x0=x0, x1=x1):
            x = lerp(x0, x1, i)
            s = lerp(S(330), S(470), j)
            return (x, -s, wing_surface_z(x, s, True, 0.003))
        ww.append(mk.sheet(fn, 2, 8, "Mat_Walkway"))
    static("Walkway_Starboard", "Exterior", merge(ww), keep_normals=True)


def _bomb(nose, length, r, mat="Mat_Bomb"):
    """Bomb along -Y from its nose point: ogive, body, tail cone and a cruciform fin."""
    n = nose
    prof = [(1e-4, 0.0), (r * 0.55, 0.05 * length), (r * 0.85, 0.12 * length), (r, 0.24 * length),
            (r, 0.62 * length), (r * 0.55, 0.85 * length), (r * 0.30, 0.90 * length),
            (1e-4, 0.90 * length)]
    body = mk.lathe(prof, n, (0, -1, 0), 14, mat, hint=(0, 0, 1))
    body.smooth_angle = 50.0
    fins = []
    y0 = n[1] - 0.78 * length
    y1 = n[1] - length
    for k in range(4):
        a = math.radians(45 + 90 * k)
        d = (math.cos(a), 0.0, math.sin(a))
        fins.append(mk.plate([(0.0, 0.0), (r * 1.15, 0.0), (r * 1.15, -(y0 - y1)),
                              (0.0, -(y0 - y1) * 0.6)], 0.004, mat,
                             origin=(n[0], y0, n[2]), u=d, v=(0, 1, 0)))
    fins.append(mk.torus((n[0], y1 + 0.01, n[2]), (0, 1, 0), r * 1.12, 0.006, 16, 4, mat))
    return merge([body] + fins)


# ----------------------------------------------------------------------------------------------
# Fuselage
# ----------------------------------------------------------------------------------------------
_KEYS = [(S(x), w, [interp(e, gt) for e in ETA]) for x, w, gt in FUS_KEYS]


def fus_zt(s):
    return interp(s, FUS_ZT)


def fus_zb(s):
    return interp(s, FUS_ZB)


def _key_at(s):
    if s <= _KEYS[0][0]:
        return _KEYS[0][1], _KEYS[0][2]
    for (s0, w0, g0), (s1, w1, g1) in zip(_KEYS, _KEYS[1:]):
        if s <= s1:
            t = (s - s0) / (s1 - s0)
            return lerp(w0, w1, t), [lerp(a, b, t) for a, b in zip(g0, g1)]
    return _KEYS[-1][1], _KEYS[-1][2]


def _ellipse(eta):
    return math.sqrt(max(0.0, 1.0 - (2.0 * eta - 1.0) ** 2))


def fus_hw_eta(s, eta):
    w, g = _key_at(s)
    eta = min(max(eta, 0.0), 1.0)
    return w * _ellipse(eta) * interp(eta, list(zip(ETA, g)))


def fus_x_at(s, z):
    """Half width of the skin at station s and height z."""
    zt, zb = fus_zt(s), fus_zb(s)
    if zt - zb < 1e-6:
        return 0.0
    return fus_hw_eta(s, (z - zb) / (zt - zb))


def fus_eta(s, z):
    zt, zb = fus_zt(s), fus_zb(s)
    return (z - zb) / max(zt - zb, 1e-9)


def fus_ring(s):
    """Section at station s: right side keel -> top on the ETA grid, then the left side back."""
    zt, zb = fus_zt(s), fus_zb(s)
    right = [(fus_hw_eta(s, e), -s, lerp(zb, zt, e)) for e in ETA]
    left = [(-x, y, z) for x, y, z in reversed(right[1:-1])]
    return right + left


def _fus_stations():
    st = {0.0}
    for x, _ in FUS_TOP_PX + FUS_BOT_PX:
        st.add(round(S(x), 4))
    for x, _, _ in FUS_KEYS:
        st.add(round(S(x), 4))
    for a, b, _, _ in (NOSE_GLASS, AIMING_WINDOW, CANOPY, HOOD, GONDOLA_WIN):
        st.update((round(a, 4), round(b, 4)))
    st.add(round(WINDSCREEN_S, 4))
    for a, b in BOMB_BAYS.values():
        st.update((round(a, 4), round(b, 4)))
    st.update(round(v, 4) for v in stations(0.0, FUS_S1, 0.16))
    out = sorted(v for v in st if 0.0 <= v <= FUS_S1)
    # merge stations closer than 2 cm (keep the zone boundaries)
    keep = [out[0]]
    for v in out[1:]:
        if v - keep[-1] > 0.02 or v == out[-1]:
            keep.append(v)
    return keep


def _in(v, a, b):
    return a <= v <= b


def fus_zone(s, eta, x):
    """What the skin is at (station, height fraction, side): None = painted skin."""
    if _in(s, *NOSE_GLASS[:2]) and _in(eta, *NOSE_GLASS[2:]):
        return "glass"
    if _in(s, *AIMING_WINDOW[:2]) and _in(eta, *AIMING_WINDOW[2:]):
        return "glass"
    if _in(s, *CANOPY[:2]) and _in(eta, *CANOPY[2:]):
        return "canopy"
    if _in(s, *HOOD[:2]) and _in(eta, *HOOD[2:]):
        return "glass"
    if _in(s, *GONDOLA_WIN[:2]) and _in(eta, *GONDOLA_WIN[2:]):
        return "glass"
    for tag, (a, b) in BOMB_BAYS.items():
        if _in(s, a, b) and eta <= BOMB_DOOR_ETA:
            return f"door_{tag}_{'R' if x > 0 else 'L'}"
    return None


def build_fuselage():
    sts = _fus_stations()
    MUST["fus_stations"] = sts
    rings = [fus_ring(s) for s in sts]
    m = mk.loft(rings, None)
    n_ring = len(rings[0])
    nr = len(ETA)
    # eta of each ring point index (right side 0..nr-1, then left side back down)
    eta_of = ETA + list(reversed(ETA[1:-1]))
    zones = {}
    for i in range(len(m.f)):
        ri, j = divmod(i, n_ring)
        s = (sts[ri] + sts[ri + 1]) / 2
        e = (eta_of[j] + eta_of[(j + 1) % n_ring]) / 2
        x = 1.0 if j < nr - 1 else -1.0
        zones.setdefault(fus_zone(s, e, x), []).append(i)
    m.smooth_angle = 35.0

    def mat(c, n):
        s = -c[1]
        return "Mat_Khaki" if fus_eta(s, c[2]) >= PAINT_ETA else "Mat_Under_Blue"

    skin = mk.weld(paint(subset(m, zones[None]), mat), 1e-6)
    skin.smooth_angle = 35.0
    static("Fuselage", "Exterior", skin, mods=[("solidify", 0.008, "Mat_Interior")])
    glass = subset(m, zones["glass"])
    glass.set_mat("Mat_Glass")
    glass.smooth_angle = 60.0
    static("Glazing", "Exterior", mk.weld(glass, 1e-6), lod=True)
    can = subset(m, zones["canopy"])
    can.set_mat("Mat_Glass_Blue")
    can.smooth_angle = 60.0
    static("Canopy_Glazing", "Exterior", mk.weld(can, 1e-6))

    # bomb-bay doors: the keel faces of each bay, hinged along their outer edge
    for tag, (a, b) in BOMB_BAYS.items():
        dr = subset(m, zones[f"door_{tag}_R"])
        dr = paint(dr, lambda c, n: "Mat_Under_Blue")
        dr.smooth_angle = 35.0
        ze = lerp(fus_zb(a), fus_zt(a), BOMB_DOOR_ETA)
        za = lerp(fus_zb(b), fus_zt(b), BOMB_DOOR_ETA)
        ha = (fus_x_at(a, ze), -a, ze)
        hb = (fus_x_at(b, za), -b, za)
        hd = mk.vsub(hb, ha)
        for side, sx in (("R", 1.0), ("L", -1.0)):
            pa = (sx * ha[0], ha[1], ha[2])
            hh = hd if sx > 0 else (-hd[0], hd[1], hd[2])
            dm = dr if sx > 0 else dr.mirrored_x()
            # positive opens: the free (inboard) edge swings down
            pivot(f"Bomb_Door_{tag}_{side}", "Exterior", pa, dm,
                  hinge_axes=door_frame(hh, (-sx, 0.0, 0.0)),
                  mods=[("solidify", 0.006, "Mat_Interior")],
                  extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 85.0,
                                      "rest": 0.0, "kind": "door", "positive": "open"}})
            MUST.setdefault("bomb_doors", []).append(f"Bomb_Door_{tag}_{side}")
    _frames()
    _fuselage_details()


def _skin_pt(s, eta, sx, off):
    """Skin point at (station, eta) on side sx, pushed outwards along the section by off."""
    zt, zb = fus_zt(s), fus_zb(s)
    z = lerp(zb, zt, eta)
    x = sx * fus_hw_eta(s, eta)
    zc = (zt + zb) / 2
    d = math.hypot(x, (z - zc) * 0.5) or 1.0
    return (x + off * x / d, -s, z + off * (z - zc) * 0.5 / d)


def _frames():
    """Glazing frames: rings and longitudinal bars just outside the skin [photos jug, 72-11]."""
    r = 0.011
    bars = []

    def ring_arc(s, e0, e1, sides=(1.0, -1.0), n=14):
        pts = []
        for e in [lerp(e0, e1, k / n) for k in range(n + 1)]:
            pts.append(_skin_pt(s, e, 1.0, 0.006))
        left = [(-p[0], p[1], p[2]) for p in reversed(pts[:-1])]
        return pts + left if len(sides) == 2 else pts

    def bar(s0, s1, eta, sx, n=10):
        return [_skin_pt(lerp(s0, s1, k / n), eta, sx, 0.006) for k in range(n + 1)]

    # nose cage: 6 rings, longitudinal bars at 4 heights each side, and the nose cap ring
    s0, s1 = NOSE_GLASS[0] + 0.06, NOSE_GLASS[1]
    for s in [0.06, 0.22, 0.42, 0.66, 0.92, 1.18, s1]:
        bars.append(mk.polytube(ring_arc(s, NOSE_GLASS[2], 1.0), r, 6, "Mat_Frame"))
    for e in (0.30, 0.48, 0.66, 0.83):
        for sx in (1.0, -1.0):
            bars.append(mk.polytube(bar(s0, s1, e, sx), r, 6, "Mat_Frame"))
    bars.append(mk.polytube(bar(0.03, s1, 1.0, 1.0), r, 6, "Mat_Frame"))
    # aiming window frame
    a0, a1, e0, e1 = AIMING_WINDOW
    for sx in (1.0, -1.0):
        bars.append(mk.polytube(bar(a0, a1, e1, sx, 6), r * 0.8, 6, "Mat_Frame"))
    for s in (a0, a1):
        pts = [_skin_pt(s, e, 1.0, 0.005) for e in (0.0, 0.05, e1)]
        bars.append(mk.polytube([(-p[0], p[1], p[2]) for p in reversed(pts[1:])] + pts, r * 0.8,
                                6, "Mat_Frame"))
    # pilot's canopy: windscreen, three frames, roof rails, the sill
    c0, c1, ce, _ = CANOPY
    for s in (c0, WINDSCREEN_S, 2.48, 2.88, 3.12, c1):
        bars.append(mk.polytube(ring_arc(s, ce, 1.0), r, 6, "Mat_Frame"))
    for e in (ce, 0.93):
        for sx in (1.0, -1.0):
            bars.append(mk.polytube(bar(c0, c1, e, sx), r, 6, "Mat_Frame"))
    bars.append(mk.polytube(bar(c0, c1, 1.0, 1.0), r, 6, "Mat_Frame"))
    # gunner's hood and gondola windows
    h0, h1, he, _ = HOOD
    for s in (h0, (h0 + h1) / 2, h1):
        bars.append(mk.polytube(ring_arc(s, he, 1.0), r, 6, "Mat_Frame"))
    for sx in (1.0, -1.0):
        bars.append(mk.polytube(bar(h0, h1, he, sx, 4), r, 6, "Mat_Frame"))
        g0, g1, ge0, ge1 = GONDOLA_WIN
        for e in (ge0, ge1):
            bars.append(mk.polytube(bar(g0, g1, e, sx, 6), r, 6, "Mat_Frame"))
        for s in (g0, (g0 + g1) / 2, g1):
            bars.append(mk.polytube([_skin_pt(s, e, sx, 0.006) for e in (ge0, ge1)], r, 6,
                                    "Mat_Frame"))
    fr = merge(bars)
    fr.smooth_angle = 60.0
    static("Glazing_Frames", "Exterior", fr)


def _fuselage_details():
    # landing light under the nose (500 W, steerable from the pilot's cabin) [drawing note]
    s = 1.10
    zb = fus_zb(s)
    static("Landing_Light", "Exterior", merge([
        mk.tube((0.0, -s, zb + 0.02), (0.0, -s, zb - 0.03), 0.10, 18, "Mat_Steel"),
        mk.disc((0.0, -s, zb - 0.031), (0, 0.4, -1), 0.085, 18, "Mat_Lamp_White"),
    ]))
    # aerial mast with the pitot tube on the cabin roof, wire to the left fin [drawing note]
    ms = S(420)
    zt = fus_zt(ms)
    top = (0.0, -ms - 0.12, zt + 0.62)
    mast = merge([
        mk.strut((0.0, -ms, zt - 0.01), top, 0.07, 0.025, 10, "Mat_Khaki"),
        mk.tube(top, (0.0, top[1] + 0.25, top[2] + 0.02), 0.009, 8, "Mat_Steel"),
    ])
    static("Aerial_Mast", "Exterior", mast)
    fin_top = (-FIN_X, -(S(1040)), Z(40))
    static("Aerial_Wire", "Exterior", mk.tube(top, fin_top, 0.0025, 4, "Mat_Steel_Dark",
                                              caps=False))
    MUST["pitot"] = (0.0, top[1] + 0.25, top[2] + 0.02)
    # tail navigation light
    static("Tail_Light", "Exterior", mk.sphere((0.0, -FUS_S1 + 0.02, fus_zt(FUS_S1) - 0.01), 0.03,
                                               8, 6, "Mat_Lamp_White"))
    # gondola fairing under the radio operator: a shallow blister [side view 745..820 px]
    g0, g1 = S(740), S(825)
    rings = []
    for k in range(9):
        s = lerp(g0, g1, k / 8)
        bump = 0.08 * math.sin(math.pi * k / 8) ** 0.6
        ring = []
        for j in range(13):
            a = math.pi * j / 12
            e = 0.10 * (1 - math.cos(a)) / 2
            x = math.cos(a) * fus_hw_eta(s, 0.06) * 0.85
            zb = fus_zb(s)
            ring.append((x, -s, zb + 0.02 - bump * math.sin(a) - e * 0.0))
        rings.append(ring)
    gm = mk.loft(rings, "Mat_Under_Blue", closed=False)
    gm.smooth_angle = 50.0
    static("Gondola_Blister", "Exterior", gm, keep_normals=False)


# ----------------------------------------------------------------------------------------------
# Tail: H-tail with twin oval fins on the tailplane tips [side view, photos]
# ----------------------------------------------------------------------------------------------
def stab_le(x):
    return lerp(STAB_LE[0], STAB_LE[1], min(abs(x) / STAB_HALF, 1.0))


def stab_pt(x, c, upper):
    le = stab_le(x)
    chord = STAB_TE - le
    t = STAB_TC * _yt(c) * chord
    tip = 1.0
    if abs(x) > STAB_HALF:
        u = min((abs(x) - STAB_HALF) / 0.09, 1.0)
        tip = math.sqrt(max(1.0 - u * u, 0.0))
    return (x, -(le + c * chord), STAB_Z + (t if upper else -t) * tip)


def _stab_ring(x, c0, c1):
    cs = _cs(c0, c1, 22)
    return [stab_pt(x, c, True) for c in cs] + [stab_pt(x, c, False) for c in reversed(cs)]


def _c_stab(x, s):
    le = stab_le(x)
    return (s - le) / (STAB_TE - le)


def fin_le(z):
    return S(interp(-z, [(-Z(y), x) for y, x in reversed(FIN_LE_PX)]))


def fin_te(z):
    return S(interp(-z, [(-Z(y), x) for y, x in reversed(FIN_TE_PX)]))


FIN_ZMIN, FIN_ZMAX = Z(182), Z(13)


def fin_pt(z, c, outer, sx=1.0):
    le, te = fin_le(z), fin_te(z)
    chord = te - le
    t = FIN_TC * _yt(c) * chord
    return (sx * FIN_X + (t if outer else -t) * sx, -(le + c * chord), z)


def fin_x_surface(s, z, outer=True):
    le, te = fin_le(z), fin_te(z)
    c = min(max((s - le) / (te - le), 0.0), 1.0)
    return fin_pt(z, c, outer)[0]


def _fin_ring(z, c0, c1):
    cs = _cs(c0, c1, 20)
    return [fin_pt(z, c, True) for c in cs] + [fin_pt(z, c, False) for c in reversed(cs)]


def build_tail():
    g = HINGE_GAP

    def tpaint(c, n):
        return "Mat_Khaki" if c[2] >= STAB_Z else "Mat_Under_Blue"

    rings = []
    for x in [0.0, 0.15, 0.30 - g]:
        rings.append(_stab_ring(x, 0.0, 1.0))
    ex = stations(0.30 + g, STAB_HALF - 0.08 - g, 0.25)
    for x in ex:
        rings.append(_stab_ring(x, 0.0, _c_stab(x, ELEV_HINGE_S) - g))
    for x in [STAB_HALF - 0.08 + g, STAB_HALF, STAB_HALF + 0.04, STAB_HALF + 0.07, STAB_HALF + 0.09]:
        rings.append(_stab_ring(x, 0.0, 1.0))
    st = paint(mk.weld(mk.loft(rings, None, cap_start=True)), tpaint)
    st.smooth_angle, st.uv_axis = 40.0, 2
    static("Stab_H_R", "Exterior", st)
    static("Stab_H_L", "Exterior", st.mirrored_x())
    erings = [_stab_ring(x, _c_stab(x, ELEV_HINGE_S) + g, 1.0) for x in ex]
    el = mk.loft(erings, None, cap_start=True, cap_end=True)
    # cut-out for the trim tab: the tab is a separate part over the same span
    el = paint(el, tpaint)
    el.smooth_angle, el.uv_axis = 40.0, 2
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a = (sx * ex[0], -ELEV_HINGE_S, STAB_Z)
        b = (sx * ex[-1], -ELEV_HINGE_S, STAB_Z)
        pivot(f"Elevator_{side}", "Exterior", a, el if sx > 0 else el.mirrored_x(),
              hinge_axes=hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        CONTROLS.append(dict(node=f"Elevator_{side}", kind="elevator", surface=f"Stab_H_{side}",
                             positive="trailing_edge_down", min_deg=-25.0, max_deg=20.0,
                             hinge=(a, b), command_sign=1.0))
    # trim tabs on the elevators' trailing edges [web]
    tx = stations(TRIM_X[0], TRIM_X[1], 0.25)
    trings = []
    for x in tx:
        c0 = _c_stab(x, TRIM_HINGE_S)
        cs = _cs(c0, 1.0, 6)
        trings.append([mk.vadd(stab_pt(x, c, True), (0, 0, 0.004)) for c in cs]
                      + [mk.vadd(stab_pt(x, c, False), (0, 0, -0.004)) for c in reversed(cs)])
    tt = paint(mk.loft(trings, None, cap_start=True, cap_end=True), tpaint)
    tt.smooth_angle = 40.0
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a = (sx * TRIM_X[0], -TRIM_HINGE_S, STAB_Z)
        b = (sx * TRIM_X[1], -TRIM_HINGE_S, STAB_Z)
        pivot(f"Trim_Elevator_{side}", f"Elevator_{side}", a, tt if sx > 0 else tt.mirrored_x(),
              hinge_axes=hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        CONTROLS.append(dict(node=f"Trim_Elevator_{side}", kind="trim_tab",
                             surface=f"Stab_H_{side}", positive="trailing_edge_down",
                             min_deg=-15.0, max_deg=15.0, hinge=(a, b), command_sign=1.0))

    # fins and rudders
    def fpaint(c, n):
        return "Mat_Khaki"

    zr0, zr1 = RUD_Z
    zs = [FIN_ZMIN + (FIN_ZMAX - FIN_ZMIN) * (1 - math.cos(math.pi * k / 40)) / 2
          for k in range(41)]
    zs = [z for z in zs if not (zr0 - g < z < zr1 + g)]
    lo = [z for z in zs if z <= zr0 - g] + [zr0 - g]
    hi = [zr1 + g] + [z for z in zs if z >= zr1 + g]
    mid = stations(zr0 + g, zr1 - g, 0.12)

    def cf(z):
        return (RUD_HINGE_S - fin_le(z)) / (fin_te(z) - fin_le(z))

    frings = [_fin_ring(z, 0.0, 1.0) for z in lo[:-1]] + [_fin_ring(lo[-1], 0.0, 1.0)]
    frings += [_fin_ring(z, 0.0, cf(z) - 0.012) for z in mid]
    frings += [_fin_ring(z, 0.0, 1.0) for z in hi]
    fm = mk.weld(mk.loft(frings, "Mat_Khaki"))
    fm.smooth_angle, fm.uv_axis = 40.0, 0
    static("Stab_V_R", "Exterior", fm)
    static("Stab_V_L", "Exterior", fm.mirrored_x())
    rrings = [_fin_ring(z, cf(z) + 0.012, 1.0) for z in mid]
    rm = paint(mk.loft(rrings, None, cap_start=True, cap_end=True), fpaint)
    rm.smooth_angle, rm.uv_axis = 40.0, 0
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * FIN_X, -RUD_HINGE_S, (zr0 + zr1) / 2)
        pivot(f"Rudder_{side}", "Exterior", o, rm if sx > 0 else rm.mirrored_x(),
              hinge_axes=hinge_frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)))
        CONTROLS.append(dict(node=f"Rudder_{side}", kind="rudder", surface=f"Stab_V_{side}",
                             positive="trailing_edge_left", min_deg=-28.0, max_deg=28.0,
                             hinge=((sx * FIN_X, -RUD_HINGE_S, zr1), (sx * FIN_X, -RUD_HINGE_S, zr0)),
                             command_sign=1.0))

    # markings on the outer faces only [drawing note]: chequer on the rudder, "PZL 37" on top
    uv = MUST["uv"]

    def side_decal(s0, s1, z0, z1, rect, nu=6, nv=6):
        def fn(i, j):
            s = lerp(s1, s0, i)  # u runs forward on the starboard (outer = +x) face
            z = lerp(z0, z1, j)
            return (fin_x_surface(s, z) + 0.003, -s, z)

        def uvf(i, j):
            return (lerp(rect[0], rect[2], i), lerp(rect[1], rect[3], j))
        return mk.sheet(fn, nu, nv, "Mat_Markings", uvf)

    def flip(r):
        return (r[2], r[1], r[0], r[3])

    ch = side_decal(S(1068), S(1102), Z(92), Z(60), uv["chequer"])
    child_mesh("Rudder_R_Markings", "Rudder_R", ch, keep_normals=True)
    chl = side_decal(S(1068), S(1102), Z(92), Z(60), flip(uv["chequer"])).mirrored_x()
    child_mesh("Rudder_L_Markings", "Rudder_L", chl, keep_normals=True)
    tx = side_decal(S(1024), S(1060), Z(42), Z(28), uv["pzl37"], 8, 3)
    static("Stab_V_R_Markings", "Exterior", tx, keep_normals=True)
    static("Stab_V_L_Markings", "Exterior",
           side_decal(S(1024), S(1060), Z(42), Z(28), flip(uv["pzl37"]), 8, 3).mirrored_x(),
           keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Nacelles, cowlings, engines, propellers
# ----------------------------------------------------------------------------------------------
NAC_TABLE = [  # s, half width, top z, bottom z (relative to the thrust line), shape exponent
    (2.56, 0.73, 0.73, -0.73, 2.0),
    (2.75, 0.71, 0.71, -0.74, 2.1),
    (3.00, 0.68, 0.66, -0.76, 2.3),
    (3.40, 0.65, 0.58, -0.77, 2.4),
    (3.90, 0.62, 0.48, -0.77, 2.5),
    (4.40, 0.58, 0.40, -0.76, 2.5),
    (4.90, 0.52, 0.30, -0.74, 2.5),
    (5.40, 0.42, 0.22, -0.66, 2.4),
    (5.90, 0.28, 0.12, -0.46, 2.3),
    (6.30, 0.06, 0.02, -0.22, 2.0),
]
GEAR_BAY = (2.90, 5.00)
GEAR_DOOR_ETA = 0.16  # fraction of the half section from the keel


def _nac_ring(s, n=32):
    hw, zt, zb, p = (interp(s, [(r[0], r[k]) for r in NAC_TABLE]) for k in (1, 2, 3, 4))
    zc = (zt + zb) / 2
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n - math.pi / 2  # start at the keel
        ca, sa = math.cos(a), math.sin(a)
        x = hw * math.copysign(abs(ca) ** (2 / p), ca)
        h = (zt - zc) if sa > 0 else (zc - zb)
        z = zc + h * math.copysign(abs(sa) ** (2 / p), sa)
        out.append((NAC_X + x, -s, z))
    return out


def build_nacelles():
    sts = [r[0] for r in NAC_TABLE]
    sts = sorted(set(sts + list(GEAR_BAY) + [3.4, 3.65, 4.15, 4.65]))
    n = 32
    rings = [_nac_ring(s, n) for s in sts]
    m = mk.loft(rings, None, cap_end=False)
    # degenerate tail point
    m.v.append((NAC_X, -6.32, -0.10))
    tip = len(m.v) - 1
    base = (len(rings) - 1) * n
    for j in range(n):
        m.face((base + j, base + (j + 1) % n, tip))
    k_door = int(round(GEAR_DOOR_ETA * n))
    doors = {"In": [], "Out": []}
    rest = []
    for i in range(len(m.f)):
        if i >= (len(rings) - 1) * n:
            rest.append(i)
            continue
        ri, j = divmod(i, n)
        s = (sts[ri] + sts[ri + 1]) / 2
        if GEAR_BAY[0] <= s <= GEAR_BAY[1] and (j < k_door or j >= n - k_door):
            doors["Out" if j < k_door else "In"].append(i)  # j from the keel towards +x first
        else:
            rest.append(i)

    def mat(c, nn):
        return "Mat_Khaki" if c[2] > -0.15 else "Mat_Under_Blue"

    nac = paint(subset(m, rest), mat)
    nac.smooth_angle = 40.0
    static("Nacelle_R", "Exterior", nac, mods=[("solidify", 0.006, "Mat_Interior")])
    static("Nacelle_L", "Exterior", nac.mirrored_x(), mods=[("solidify", 0.006, "Mat_Interior")])
    for tag in ("Out", "In"):
        dm = paint(subset(m, doors[tag]), lambda c, nn: "Mat_Under_Blue")
        dm.smooth_angle = 40.0
        # hinge along the door's outer edge (at the door's highest points)
        sgn = 1.0 if tag == "Out" else -1.0
        ke = k_door if tag == "Out" else n - k_door
        ha = _nac_ring(GEAR_BAY[0], n)[ke]
        hb = _nac_ring(GEAR_BAY[1], n)[ke]
        hd = mk.vsub(hb, ha)
        for side, sx in (("R", 1.0), ("L", -1.0)):
            pa = (sx * ha[0], ha[1], ha[2])
            hh = hd if sx > 0 else (-hd[0], hd[1], hd[2])
            out_dir = sx * sgn
            pivot(f"Gear_Door_{side}_{tag}", "Exterior", pa, dm if sx > 0 else dm.mirrored_x(),
                  hinge_axes=door_frame(hh, (-out_dir, 0.0, 0.0)),
                  mods=[("solidify", 0.005, "Mat_Interior")],
                  extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 95.0,
                                      "rest": 0.0, "kind": "door", "positive": "open"}})

    # NACA cowl with cooling gills, open front showing the engine [photos 72-11, MLP Pegasus]
    c0, c1 = COWL_S
    prof = [(0.60, c0 + 0.10), (0.62, c0 + 0.03), (0.67, c0 + 0.0), (0.72, c0 + 0.02),
            (0.74, c0 + 0.08), (COWL_R + 0.01, c0 + 0.30), (COWL_R + 0.01, c1 - 0.25),
            (0.735, c1 - 0.05), (0.73, c1)]
    cowl = mk.lathe([(r, -s) for r, s in prof], (NAC_X, 0.0, 0.0), (0, 1, 0), 40, None,
                    hint=(0, 0, 1))
    cowl = paint(cowl, lambda c, nn: "Mat_Khaki" if c[2] > -0.2 else "Mat_Under_Blue")
    # the lathe profile is open at both ends: inner lip continues inward as a baffle
    cowl.smooth_angle = 40.0
    static("Cowl_R", "Exterior", cowl, mods=[("solidify", 0.006, "Mat_Steel_Dark")])
    static("Cowl_L", "Exterior", cowl.mirrored_x(), mods=[("solidify", 0.006, "Mat_Steel_Dark")])
    gills = []
    for k in range(18):
        a = 2 * math.pi * (k + 0.5) / 18
        d = (math.sin(a), 0.0, math.cos(a))
        p0 = (NAC_X + d[0] * 0.735, -(c1 - 0.02), d[2] * 0.735)
        p1 = (NAC_X + d[0] * 0.745, -(c1 + 0.20), d[2] * 0.745)
        gills.append(mk.obox(p0, p1, 0.20, 0.008, "Mat_Steel_Dark", up=d))
    gm = merge(gills)
    static("Cowl_Gills_R", "Exterior", gm)
    static("Cowl_Gills_L", "Exterior", gm.mirrored_x())
    # exhaust: collector inside the lip, outlet pipe under the nacelle's outer side
    ex = mk.polytube([(NAC_X + 0.55, -(c1 - 0.10), -0.38), (NAC_X + 0.62, -(c1 + 0.20), -0.45),
                      (NAC_X + 0.60, -(c1 + 0.75), -0.52)], 0.07, 12, "Mat_Exhaust")
    static("Exhaust_R", "Exterior", ex)
    static("Exhaust_L", "Exterior", ex.mirrored_x())
    MUST["exhaust_end"] = (NAC_X + 0.60, -(c1 + 0.75), -0.52)
    # carburettor intake under the nacelle [drawing note]
    it = merge([mk.box((NAC_X, -(c1 + 0.20), -0.79), (0.22, 0.50, 0.12), "Mat_Under_Blue"),
                mk.box((NAC_X, -(c1 - 0.06), -0.79), (0.18, 0.02, 0.08), "Mat_Black")])
    static("Carb_Intake_R", "Exterior", it)
    static("Carb_Intake_L", "Exterior", it.mirrored_x())
    # gear position indicator rods on top of the nacelles [web]
    gi = mk.tube((NAC_X + 0.12, -3.2, 0.64), (NAC_X + 0.12, -3.2, 0.74), 0.008, 6, "Mat_Lamp_Red")
    static("Gear_Indicator_R", "Exterior", gi)
    static("Gear_Indicator_L", "Exterior", gi.mirrored_x())


def build_engines():
    """Bristol Pegasus XX (PZL-built): 9 cylinders, reduction gear, collector ring [MLP photos]."""
    parts = []
    o = (NAC_X, -2.10, 0.0)
    parts.append(mk.tube((NAC_X, -1.90, 0.0), (NAC_X, -2.35, 0.0), 0.33, 24, "Mat_Engine_Black"))
    parts.append(mk.lathe([(0.10, 1.66), (0.22, 1.70), (0.30, 1.80), (0.33, 1.90)],
                          (NAC_X, 0.0, 0.0), (0, -1, 0), 24, "Mat_Engine_Black", hint=(0, 0, 1)))
    for k in range(9):
        a = 2 * math.pi * k / 9
        d = (math.sin(a), 0.0, math.cos(a))
        base = mk.vadd(o, mk.vmul(d, 0.30))
        head = mk.vadd(o, mk.vmul(d, 0.66))
        parts.append(mk.tube(base, mk.vadd(o, mk.vmul(d, 0.56)), 0.085, 12, "Mat_Engine_Black"))
        for f in range(7):  # cooling fins
            c = mk.vadd(o, mk.vmul(d, 0.36 + 0.03 * f))
            parts.append(mk.tube(mk.vadd(c, mk.vmul(d, -0.004)), mk.vadd(c, mk.vmul(d, 0.004)),
                                 0.11, 12, "Mat_Engine_Black"))
        parts.append(mk.tube(mk.vadd(o, mk.vmul(d, 0.56)), head, 0.095, 12, "Mat_Engine_Alu"))
        parts.append(mk.tube(mk.vadd(head, (0, 0.03, 0)), mk.vadd(head, (0, 0.10, 0)), 0.025, 6,
                             "Mat_Engine_Alu"))  # rocker box
        pr = mk.vadd(o, mk.vmul(d, 0.62))
        parts.append(mk.polytube([mk.vadd(pr, (0, 0.05, 0)), mk.vadd(pr, (0, 0.13, 0)),
                                  mk.vadd(mk.vadd(o, mk.vmul(d, 0.60)), (0, 0.20, 0))], 0.022, 6,
                                 "Mat_Exhaust"))
    parts.append(mk.torus((NAC_X, -1.90, 0.0), (0, 1, 0), 0.60, 0.045, 36, 8, "Mat_Exhaust"))
    eng = merge(parts)
    eng.smooth_angle = 40.0
    static("Engine_R", "Engine_Bay", eng)
    static("Engine_L", "Engine_Bay", eng.mirrored_x())
    mount = []
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        d = (math.sin(a), 0.0, math.cos(a))
        mount.append(mk.tube(mk.vadd((NAC_X, -2.36, 0.0), mk.vmul(d, 0.30)),
                             mk.vadd((NAC_X, -2.95, 0.0), mk.vmul(d, 0.50)), 0.02, 6, "Mat_Steel"))
    mount.append(mk.lathe([(0.55, 2.95), (0.55, 2.96)], (NAC_X, 0.0, 0.0), (0, -1, 0), 24,
                          "Mat_Steel_Dark", hint=(0, 0, 1)))
    mm = merge(mount)
    static("Engine_Mount_R", "Engine_Bay", mm)
    static("Engine_Mount_L", "Engine_Bay", mm.mirrored_x())
    # oil tank (115 l) in each nacelle behind the firewall [web]
    ot = mk.tube((NAC_X, -3.05, 0.25), (NAC_X, -3.75, 0.25), 0.24, 16, "Mat_Alu")
    static("Oil_Tank_R", "Engine_Bay", ot)
    static("Oil_Tank_L", "Engine_Bay", ot.mirrored_x())


def build_props():
    R = PROP_DIAMETER / 2
    pitch = 3.6
    st = [0.12, 0.18, 0.26, 0.36, 0.48, 0.60, 0.72, 0.82, 0.90, 0.96, 0.99, 1.0]
    chord = [0.13, 0.20, 0.25, 0.27, 0.27, 0.26, 0.24, 0.21, 0.18, 0.14, 0.09, 0.03]
    thick = [0.12, 0.07, 0.045, 0.034, 0.027, 0.022, 0.018, 0.015, 0.012, 0.010, 0.007, 0.003]
    rings = []
    for s, c, t in zip(st, chord, thick):
        r = s * R
        beta = math.atan2(pitch, 2 * math.pi * max(r, 0.2))
        ring = []
        for k in range(20):
            a = 2 * math.pi * k / 20
            cx, ty = 0.5 * c * math.cos(a), 0.5 * t * math.sin(a) * (0.75 + 0.25 * math.cos(a))
            ring.append((cx * math.cos(beta) - ty * math.sin(beta),
                         cx * math.sin(beta) + ty * math.cos(beta), r))
        rings.append(ring)
    blade = mk.loft(rings, "Mat_Prop_Metal", cap_start=True, cap_end=True)
    blade.smooth_angle = 60.0
    tips = mk.loft(rings[-3:], "Mat_Prop_Tip", cap_end=True)
    blades = []
    for k in range(3):
        blades.append(blade.copy().rotate((0, 1, 0), 120.0 * k))
        blades.append(tips.copy().rotate((0, 1, 0), 120.0 * k))
    hub = merge([
        mk.tube((0, -0.12, 0), (0, 0.10, 0), 0.16, 24, "Mat_Steel"),
        mk.lathe([(0.16, 0.10), (0.15, 0.16), (0.11, 0.22), (0.05, 0.26), (1e-4, 0.27)],
                 (0, 0, 0), (0, 1, 0), 24, "Mat_Steel", hint=(0, 0, 1)),
    ] + [mk.tube((0, 0, 0), mk.vmul((math.sin(math.radians(120 * k)), 0,
                                     math.cos(math.radians(120 * k))), 0.24), 0.075, 12,
                 "Mat_Steel") for k in range(3)])
    base = merge(blades + [hub])
    spin = {"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin",
                        "positive": "cw_from_pilot"}}
    for i, sx in ((1, -1.0), (2, 1.0)):
        po = (sx * NAC_X, -PROP_S, 0.0)
        pm = base.copy().translate(po)  # not mirrored: both propellers turn the same way
        pivot(f"Prop_{i}", "Exterior", po, pm, extras=spin)
        dsc = mk.disc(po, (0, 1, 0), R, 48, "Mat_Prop_Disc")
        dsc.add(mk.disc(po, (0, -1, 0), R, 48, "Mat_Prop_Disc"))
        node(f"Prop_{i}_Disc", f"Prop_{i}", "mesh", origin=po, mesh=dsc, hidden=True, lod=False,
             keep_normals=True)
        point(f"Pt_Thrust_{i}", po)
        e = MUST["exhaust_end"]
        point(f"Pt_Exhaust_{i}", (sx * e[0], e[1], e[2]))


# ----------------------------------------------------------------------------------------------
# Undercarriage: one oleo leg with twin wheels per nacelle, retracting aft; tail wheel
# ----------------------------------------------------------------------------------------------
def _wheel(c):
    rm = WHEEL_R - 0.10
    tyre = mk.torus(c, (1, 0, 0), rm, 0.10, 36, 12, "Mat_Rubber")
    tyre.transform(lambda p: (c[0] + (p[0] - c[0]) * 1.15, p[1], p[2]))
    hub = merge([
        mk.lathe([(0.05, -0.10), (rm - 0.01, -0.08), (rm - 0.01, 0.08), (0.05, 0.10)], c,
                 (1, 0, 0), 24, "Mat_Alu", hint=(0, 0, 1)),
        mk.tube(mk.vadd(c, (-0.11, 0, 0)), mk.vadd(c, (0.11, 0, 0)), 0.05, 12, "Mat_Steel"),
    ])
    return merge([tyre, hub])


def build_gear():
    hp, ax = GEAR_HINGE, AXLE
    leg = merge([
        mk.tube(hp, mk.vlerp(hp, ax, 0.55), 0.075, 16, "Mat_Steel_Dark"),  # oleo cylinder
        mk.tube(mk.vlerp(hp, ax, 0.50), mk.vadd(ax, (0, 0, 0.10)), 0.055, 14, "Mat_Steel"),
        mk.tube((hp[0] - 0.20, hp[1], hp[2]), (hp[0] + 0.20, hp[1], hp[2]), 0.06, 12,
                "Mat_Steel_Dark"),  # trunnion
        mk.obox(mk.vadd(ax, (-0.30, 0, 0.05)), mk.vadd(ax, (0.30, 0, 0.05)), 0.10, 0.10,
                "Mat_Steel_Dark"),  # axle beam
        mk.tube(mk.vlerp(hp, ax, 0.35), (hp[0], hp[1] + 0.55, hp[2] - 0.05), 0.03, 8,
                "Mat_Steel"),  # retraction jack
    ])
    leg.smooth_angle = 35.0
    wheels = merge([_wheel((ax[0] + dx, ax[1], ax[2])) for dx in (-0.17, 0.17)])
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * hp[0], hp[1], hp[2])
        pivot(f"Gear_Main_{side}", "Exterior", o, leg if sx > 0 else leg.mirrored_x(),
              extras={"control": {"axis": "X", "unit": "deg", "min": -95.0, "max": 0.0,
                                  "rest": 0.0, "kind": "gear_retraction",
                                  "positive": "leg_forward", "retracted_deg": -95.0}})
        wo = (sx * ax[0], ax[1], ax[2])
        pivot(f"Wheel_Main_{side}", f"Gear_Main_{side}", wo,
              wheels if sx > 0 else wheels.mirrored_x(),
              extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        point(f"Pt_Gear_Contact_Main_{side}", (sx * ax[0], ax[1], ax[2] - WHEEL_R),
              extras={"gear": {"radius_m": WHEEL_R, "strut_travel_m": AXLE_TRAVEL,
                               "spring_axis": "+Y", "twin_wheels": True}})

    # tail: oleo strut with a castering wheel ("skid with a small wheel, 180 deg") [drawing]
    wc, ft = TAIL_WHEEL_C, TAIL_FORK_TOP
    strut = merge([
        mk.tube((0.0, -10.70, fus_zb(10.70) + 0.04), ft, 0.04, 10, "Mat_Steel_Dark"),
        mk.tube((0.0, -11.30, fus_zb(11.30) + 0.03), ft, 0.025, 8, "Mat_Steel"),
    ])
    static("Tail_Wheel_Strut", "Exterior", strut)
    fork = merge([
        mk.tube(ft, (0.0, ft[1], ft[2] - 0.06), 0.03, 10, "Mat_Steel_Dark"),
        mk.obox((0.06, ft[1], ft[2] - 0.06), (0.06, wc[1], wc[2]), 0.02, 0.035, "Mat_Steel_Dark",
                up=(0, 1, 0)),
        mk.obox((-0.06, ft[1], ft[2] - 0.06), (-0.06, wc[1], wc[2]), 0.02, 0.035,
                "Mat_Steel_Dark", up=(0, 1, 0)),
        mk.box((0.0, ft[1], ft[2] - 0.06), (0.14, 0.05, 0.03), "Mat_Steel_Dark"),
    ])
    pivot("Tail_Wheel_Fork", "Exterior", ft, fork,
          extras={"control": {"axis": "Y", "unit": "deg", "min": -180.0, "max": 180.0,
                              "rest": 0.0, "kind": "caster"}})
    tw = merge([mk.torus(wc, (1, 0, 0), TAIL_WHEEL_R - 0.04, 0.04, 24, 8, "Mat_Rubber"),
                mk.tube(mk.vadd(wc, (-0.045, 0, 0)), mk.vadd(wc, (0.045, 0, 0)),
                        TAIL_WHEEL_R - 0.05, 16, "Mat_Alu")])
    pivot("Wheel_Tail", "Tail_Wheel_Fork", wc, tw,
          extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
    point("Pt_Gear_Contact_Tail", (0.0, wc[1], wc[2] - TAIL_WHEEL_R),
          extras={"gear": {"radius_m": TAIL_WHEEL_R, "strut_travel_m": 0.08, "spring_axis": "+Y"}})


def build_points():
    point("Pt_Eye", EYE_PILOT)
    point("Pt_Eye_Commander", EYE_COMMANDER)
    point("Pt_Eye_Gunner", EYE_GUNNER)
    point("Pt_Eye_Radio", EYE_RADIO)
    point("Pt_Head_Pivot", (EYE_PILOT[0], EYE_PILOT[1] - 0.09, EYE_PILOT[2] - 0.10))
    point("Pt_Pitot", MUST["pitot"])
    point("Pt_Landing_Light", (0.0, -1.10, fus_zb(1.10) - 0.03))
    point("Pt_Cam_Chase", (0.0, -26.0, 5.0))
    point("Pt_Cam_Tail", (0.0, -14.5, 2.6))
    point("Pt_Cam_Wing_R", (7.5, -2.5, 1.6))
    point("Pt_Cam_Wing_L", (-7.5, -2.5, 1.6))


def build():
    """Fill the registries. MUST['uv'] / MUST['uv_dials'] (atlas rectangles) must be set first."""
    for k in ("uv", "uv_dials"):
        if k not in MUST:
            raise ValueError(f"geom.build: MUST['{k}'] (texture atlas rectangles) is not set")
    node("Aircraft", None)
    for g in ("Exterior", "Cockpit", "Engine_Bay"):
        node(g, "Aircraft")
    build_fuselage()
    build_wing()
    build_tail()
    build_nacelles()
    build_engines()
    build_props()
    build_gear()
    build_points()
    import cockpit

    cockpit.build_cockpit()

    # mass budget: kg per item; cg and box measured from the named nodes unless given.
    # Empty 4935 kg [web: polot.net, 1939.pl, PZL.37B]; every split below is ASSUMED
    # (README "Mass budget").
    B = MASS_BUDGET
    B.append(dict(part="engines_pegasus_xx_with_accessories", kg=2 * 547.0,
                  nodes=["Engine_L", "Engine_R", "Engine_Mount_L", "Engine_Mount_R"]))
    B.append(dict(part="propellers", kg=2 * 140.0, nodes=["Prop_1_Mesh", "Prop_2_Mesh"]))
    B.append(dict(part="cowls_nacelles_oil_tanks", kg=2 * 130.0,
                  nodes=["Cowl_L", "Cowl_R", "Nacelle_L", "Nacelle_R", "Oil_Tank_L",
                         "Oil_Tank_R", "Exhaust_L", "Exhaust_R"]))
    B.append(dict(part="wing_with_slats_flaps_ailerons", kg=1250.0,
                  nodes=["Wing_L", "Wing_R", "Aileron_L_Mesh", "Aileron_R_Mesh"]))
    B.append(dict(part="fuselage_structure_glazing", kg=830.0,
                  nodes=["Fuselage", "Glazing", "Canopy_Glazing"]))
    B.append(dict(part="tail_unit", kg=210.0,
                  nodes=["Stab_H_L", "Stab_H_R", "Stab_V_L", "Stab_V_R", "Elevator_L_Mesh",
                         "Elevator_R_Mesh", "Rudder_L_Mesh", "Rudder_R_Mesh"]))
    B.append(dict(part="main_gear", kg=2 * 215.0,
                  nodes=["Gear_Main_L_Mesh", "Gear_Main_R_Mesh", "Wheel_Main_L_Mesh",
                         "Wheel_Main_R_Mesh"]))
    B.append(dict(part="tail_wheel", kg=40.0, nodes=["Tail_Wheel_Strut", "Tail_Wheel_Fork_Mesh",
                                                     "Wheel_Tail_Mesh"]))
    B.append(dict(part="fuel_tanks_and_system", kg=170.0, nodes=MUST["fuel_tank_nodes"]))
    B.append(dict(part="equipment_radio_racks_seats", kg=371.0, nodes=MUST["equipment_nodes"],
                  centreline=True))
    MUST["empty_parts"] = len(B)
    B.append(dict(part="crew_4", kg=4 * 90.0, cg=MUST["crew_cg"], size=(0.6, 8.0, 1.0)))
    B.append(dict(part="fuel_1246_l", kg=945.0, nodes=MUST["fuel_tank_nodes"]))
    B.append(dict(part="oil_230_l", kg=207.0, nodes=["Oil_Tank_L", "Oil_Tank_R"]))
    B.append(dict(part="guns_ammunition", kg=100.0, nodes=MUST["gun_nodes"]))
    B.append(dict(part="bombs_fuselage_4x110", kg=440.0, nodes=["Bombs_Fuselage"]))
    B.append(dict(part="bombs_wing_16x110", kg=1760.0, nodes=["Wing_Bombs_L", "Wing_Bombs_R"]))

    # collision primitives, measured from these nodes by build.py
    C = COLLIDERS
    C.append(dict(name="COL_Fuselage_capsule", shape="capsule", nodes=["Fuselage"]))
    C.append(dict(name="COL_Wing_R_box", shape="box", nodes=["Wing_R", "Aileron_R_Mesh"]))
    C.append(dict(name="COL_Wing_L_box", shape="box", nodes=["Wing_L", "Aileron_L_Mesh"]))
    C.append(dict(name="COL_Nacelle_R_box", shape="box", nodes=["Nacelle_R", "Cowl_R"]))
    C.append(dict(name="COL_Nacelle_L_box", shape="box", nodes=["Nacelle_L", "Cowl_L"]))
    C.append(dict(name="COL_StabH_box", shape="box",
                  nodes=["Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh"]))
    C.append(dict(name="COL_StabV_R_box", shape="box", nodes=["Stab_V_R", "Rudder_R_Mesh"]))
    C.append(dict(name="COL_StabV_L_box", shape="box", nodes=["Stab_V_L", "Rudder_L_Mesh"]))
    C.append(dict(name="COL_Prop_1_sphere", shape="sphere", nodes=["Engine_L", "Prop_1_Mesh"]))
    C.append(dict(name="COL_Prop_2_sphere", shape="sphere", nodes=["Engine_R", "Prop_2_Mesh"]))
    C.append(dict(name="COL_Gear_R_box", shape="box", nodes=["Gear_Main_R_Mesh",
                                                             "Wheel_Main_R_Mesh"]))
    C.append(dict(name="COL_Gear_L_box", shape="box", nodes=["Gear_Main_L_Mesh",
                                                             "Wheel_Main_L_Mesh"]))
    return NODES
