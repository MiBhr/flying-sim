"""Albatros B.IIa "Ada" (Alb. B.II 1302/15, Polish Air Force 1919-1920): geometry of the aircraft.

build() fills the registries below. Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the front face of the propeller hub, Z = 0 on the thrust line (crankshaft axis),
    X = 0 on the centreline. A station s (metres aft of the datum) is y = -s.
build.py later re-bases everything to the centre of mass.

Calibration [plan] (README "Calibration"): the 3-view is a photograph of a printed sheet
(reference/d7c43944-a2d9-4558-a35d-9459dac78122.jpeg) without a legible scale. The photograph
scales the two page axes differently, so each view gets its own scale:
    side view, along the fuselage  152.5 px/m  (prop hub face .. rudder trailing edge = 7.65 m)
    side view, vertical            160.0 px/m  (750 mm wheel = 120 px; 3-point height -> 3.15 m)
    front view, spanwise           145.8 px/m  (upper wing half span = 6.40 m, span 12.8 m)
    bottom view (Ark.6 sheet)      104.4 px/m  (prop .. rudder = 7.65 m; fuselage widths)
    top view (Ark.6 sheet)         106.7 px/m  (prop .. rudder = 7.65 m; wing chord, ailerons)
The numbers below are already converted to metres; the pixel readings are in the README.
"""

import math

from lib import meshkit as mk
from lib.meshkit import Mesh, interp, lerp, merge

AIRCRAFT_ID = "albatros_b2"
AIRCRAFT_NAME = 'Albatros B.IIa "Ada", Alb. B.II 1302/15, Polish Air Force 1919-1920'
SCHEMA = 1

IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

# ----------------------------------------------------------------------------------------------
# Dimensions
# ----------------------------------------------------------------------------------------------
LENGTH = 7.65  # [plan] booklet technical data
SPAN = 12.80  # [plan] booklet technical data (upper wing)
HEIGHT = 3.15  # [plan] booklet technical data (3-point attitude)
MAX_TAKEOFF_KG = 1079.0  # [web] pl.wikipedia / Herris (B.IIa); empty 720 kg [plan]
SPAN_LOWER = 11.20  # [plan] front view: lower/upper half span 820/933 px -> 11.25 m (web 11.1)

# wings [plan side + top + bottom view]
CHORD = 1.88  # mean of side view 1.91, top view 1.81, bottom view 1.89 m
WING_LE_S = 1.18  # both wings: side view 213/212 px -> no stagger
LE_Y = -WING_LE_S
TE_Y = LE_Y - CHORD
UP_Z = 1.37  # upper wing chord line at mid chord [side view 109 px]
LO_Z = -0.56  # lower wing chord line at the root [side view 418 px]
LO_ROOT_X = 0.42  # lower wing root, just inside the fuselage side
LO_DIHEDRAL = 1.6  # deg [side view: the lower wing band rises 26 px over the span]
UP_DIHEDRAL = 0.0  # deg [side view: the upper wing band is only its own thickness]
INCIDENCE = 1.0  # deg [side view: 0 +- 1 deg readable; see README]
AF_T, AF_M, AF_P = 0.065, 0.045, 0.35  # thickness, camber, camber position ["Przekroj" drawing]
TIP_T, TIP_A, TIP_B = 0.32, 0.32, 0.18  # tip: spanwise length, LE / TE corner recess [top view]
AIL_X0 = 3.70  # inner end of the ailerons [front view 538 px, top view 393 px]
AIL_HINGE_Y = -2.48  # hinge line 0.58 m ahead of the wing trailing edge [top view]
AIL_OVERHANG = 0.12  # aileron trailing edge behind the wing trailing edge [side + top view]
UP_CUT_HW, UP_CUT_D = 0.45, 0.20  # trailing-edge cut-out over the pilot [top view]
LO_CUT_X, LO_CUT_Y, LO_CUT_R = 0.80, LE_Y - 0.89, 0.10  # lower root cut-outs [bottom view]
STRUT_X = (2.54, 5.32)  # interplane strut stations [front view 370 / 775 px]
SPAR_C = (0.09, 0.46)  # strut positions in chord fractions [side view 227 / 337 px]
HINGE_GAP = 0.008

# fuselage [plan side view (z), bottom view (half width)]
FUS_S0, FUS_S1 = 0.14, 7.04  # nose plate .. rudder post
# Heights above the thrust line (propeller shaft) from the two side views of the 3-view. The
# photographed page is curled, and the two views are mirror images, so the curl moves them in
# opposite directions (no difference at s 2, about 0.2 m at the tail): each height is the mean of
# the two views (view A: 148 px/m along, 147 px/m vertical; view B: 150.7 / 160 px/m; both checked
# on the 0.75 m wheel and the 2.70 m propeller). FUS_ZT is the top longeron: nearly level from the
# engine bay to behind the rear cockpit, then a straight fall to the rudder post; the top deck is
# crowned above it by FUS_CROWN on the centre line. FUS_ZB: convex belly, deepest under the lower
# wing, which sits on the bottom longerons.
FUS_ZT = [(0.14, 0.12), (0.24, 0.20), (0.36, 0.235), (0.60, 0.255), (1.23, 0.27), (1.91, 0.28),
          (2.60, 0.29), (3.90, 0.30), (5.25, 0.29), (6.00, 0.265), (6.60, 0.245), (7.04, 0.23)]
FUS_ZB = [(0.14, -0.14), (0.42, -0.245), (0.59, -0.367), (0.76, -0.43), (0.93, -0.476),
          (1.09, -0.517), (1.43, -0.558), (1.94, -0.592), (2.45, -0.575), (2.95, -0.545),
          (3.63, -0.505), (3.93, -0.474), (4.61, -0.38), (5.28, -0.29), (5.96, -0.21),
          (6.64, -0.17), (7.04, -0.12)]
# crown of the top deck over the top longerons: the owner's trace of the highest line of the top
# surface on side view A, minus the longeron line in the same view (so the page curl cancels).
# It rises from the nose cap to the observer's windscreen, stays high over both cockpits (the
# dips of the outline are the edges of the round openings cut into it) and runs out by s 6.
FUS_CROWN = [(0.30, 0.0), (0.55, 0.035), (0.89, 0.095), (1.23, 0.165), (1.40, 0.19), (1.80, 0.16),
             (2.30, 0.14), (2.80, 0.125), (3.19, 0.11), (3.39, 0.09), (3.66, 0.07), (3.93, 0.054),
             (4.27, 0.048), (4.61, 0.034), (4.95, 0.03), (5.30, 0.02), (6.00, 0.0)]
ENGINE_OPENING = (0.28, 1.25, 0.085)  # opening in the deck hugging the cylinders: s0, s1, half width
FUS_HW = [(0.14, 0.14), (0.35, 0.305), (0.93, 0.445), (2.03, 0.47), (3.47, 0.36), (4.43, 0.29),
          (5.38, 0.205), (6.25, 0.11), (7.04, 0.05)]
# Section: a rectangle whose corners are rounded with radius FUS_R. The nose cap (metal 10e) is
# rounded all round, from s 0.55 back the fuselage is a slab-sided box with sharp longeron edges:
# flat sides, flat top deck, flat bottom (museum photos Albatros-B-IIa-L.30-*, card-model photos,
# owner's reference renders reference/wojtek-fikus-ada-*.jpg, sheets 10a-10c)
FUS_R = [(0.14, 0.11), (0.25, 0.08), (0.40, 0.035), (0.55, 0.012), (7.04, 0.008)]
# metal nose cap 10e: its rear edge is a slanted seam, further aft at the bottom than at the top
# [museum photos: grey cap, camouflaged side panel with the louvres behind it]
NOSE_CAP_S = (0.40, 0.62)  # seam station at the top longeron, at the bottom longeron
NOSE_DECK_S = 1.30  # grey metal top deck and the sill strip along the top longeron ahead of here
NOSE_SILL_H = 0.045  # height of that sill strip down the side
NOSE_CHIN_S = 1.00  # grey metal underside of the nose ahead of here
COCKPITS = {"Front": (1.38, 2.04), "Rear": (2.45, 3.10)}  # openings [top view, sheet 10c]
COCKPIT_HW = 0.33  # round openings [owner, reference renders, top view]

# tail [plan side + bottom view]
STAB_Z = 0.23  # tailplane on the top longerons [mean of the two side views]
TAIL_DZ = -0.07  # fin, rudder and their fittings, relative to the first (single-view) reading
STAB_T = 0.045
ELEV_HINGE_Y = -7.00
RUD_HINGE_Y = -7.04

# undercarriage [plan side + front view]
AXLE_Y, AXLE_Z = -1.36, -1.48  # axle height: mean of the two side views (-1.53, -1.42)
WHEEL_R = 0.375  # 750 x 99 mm [web]; drawing 120 px / 160 px/m = 0.75 m
TYRE_R = 0.050
TRACK = 2.09  # [front view 305 px]
AXLE_TRAVEL = 0.07
SKID_PIVOT = (0.0, -6.38, -0.20)  # [mean of the two side views]
SKID_TIP = (0.0, -6.95, -0.42)

# powerplant [plan side view]
PROP_DIAMETER = 2.70  # [side 430 px vertical, front 395 px]
CYL_S0, CYL_PITCH = 0.38, 0.16
RAD_C, RAD_SIZE = (0.0, -1.10, 1.18), (0.65, 0.13, 0.34)  # at the upper-wing LE, top flush with the wing

# cockpit
EYE_REAR = (0.0, -2.98, 0.56)
EYE_FRONT = (0.0, -1.88, 0.54)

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


def outward(m, centre):
    """Flip faces whose normal points towards the given interior point (convex-ish solids)."""
    for i in range(len(m.f)):
        c, n = face_info(m, i)
        if mk.vdot(n, mk.vsub(c, centre)) < 0:
            m.f[i] = tuple(reversed(m.f[i]))
            if m.fuv[i] is not None:
                m.fuv[i] = tuple(reversed(m.fuv[i]))
    return m


# ----------------------------------------------------------------------------------------------
# Wings: one planform/section description per wing, no branches beyond the two wings
# ----------------------------------------------------------------------------------------------
WINGS = {
    "Upper": dict(half=SPAN / 2, root_x=0.0, z0=UP_Z, dih=UP_DIHEDRAL),
    "Lower": dict(half=SPAN_LOWER / 2, root_x=LO_ROOT_X, z0=LO_Z, dih=LO_DIHEDRAL),
}


def _tip(w, ax):
    x0 = WINGS[w]["half"] - TIP_T
    if ax <= x0:
        return 0.0, 0.0
    u = min((ax - x0) / TIP_T, 1.0)
    k = 1.0 - math.sqrt(max(1.0 - u * u, 0.0))
    return TIP_A * k, TIP_B * k


def _tip_thick(w, ax):
    """Thickness scale in the tip zone: a quarter ellipse closing to zero at the tip bow, so the
    upper and lower skins meet in a rounded edge (no flat end plate)."""
    x0 = WINGS[w]["half"] - TIP_T
    if ax <= x0:
        return 1.0
    u = min((ax - x0) / TIP_T, 1.0)
    return math.sqrt(max(1.0 - u * u, 0.0))


def wing_le(w, x):
    return LE_Y - _tip(w, abs(x))[0]


def wing_te(w, x):
    ax = abs(x)
    te = TE_Y
    if w == "Upper":
        if ax >= AIL_X0:
            te = TE_Y - AIL_OVERHANG
        if ax < UP_CUT_HW:
            te += UP_CUT_D * math.sqrt(1.0 - (ax / UP_CUT_HW) ** 2)
    elif ax <= LO_CUT_X:
        te = LO_CUT_Y
        if ax > LO_CUT_X - LO_CUT_R:
            u = (ax - (LO_CUT_X - LO_CUT_R)) / LO_CUT_R
            te = LO_CUT_Y - (LO_CUT_Y - TE_Y) * (1.0 - math.sqrt(max(1.0 - u * u, 0.0)))
    return te + _tip(w, ax)[1]


def _yt(c):
    c = min(max(c, 0.0), 1.0)
    return 5 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3
                - 0.1015 * c ** 4)


def _camber(c):
    if c < AF_P:
        return AF_M / AF_P ** 2 * (2 * AF_P * c - c * c)
    return AF_M / (1 - AF_P) ** 2 * ((1 - 2 * AF_P) + 2 * AF_P * c - c * c)


_SIN_I = math.sin(math.radians(INCIDENCE))


def wing_pt(w, x, c, upper, dz=0.0):
    """Point of wing w at span x, chord fraction c (0 = LE) on the upper/lower surface."""
    W = WINGS[w]
    le = wing_le(w, x)
    te = wing_te(w, x)
    chord = le - te
    y = le - c * chord
    t = AF_T * _yt(c) * chord * _tip_thick(w, abs(x))
    z = W["z0"] + _camber(c) * chord + (t if upper else -t)
    z += (y - (LE_Y - 0.5 * CHORD)) * _SIN_I
    z += max(abs(x) - W["root_x"], 0.0) * math.tan(math.radians(W["dih"]))
    return (x, y, z + dz)


def wing_surface_z(w, x, y, upper, dz=0.0):
    le, te = wing_le(w, x), wing_te(w, x)
    c = min(max((le - y) / (le - te), 0.0), 1.0)
    return wing_pt(w, x, c, upper, dz)[2]


def chord_line_z(w, x, y):
    return (wing_surface_z(w, x, y, True) + wing_surface_z(w, x, y, False)) / 2


N_AF = 26


def _ring(w, x, c0, c1):
    cs = [c0 + (c1 - c0) * (1 - math.cos(math.pi * k / (N_AF - 1))) / 2 for k in range(N_AF)]
    up = [wing_pt(w, x, c, True) for c in cs]
    lo = [wing_pt(w, x, c, False) for c in reversed(cs)]
    if c0 < 1e-9:
        lo[-1] = wing_pt(w, x, 0.0025, False)
    return up + lo


def _c_hinge(w, x, off):
    le, te = wing_le(w, x), wing_te(w, x)
    return (le - (AIL_HINGE_Y + off)) / (le - te)


def _tip_stations(w):
    x0 = WINGS[w]["half"] - TIP_T
    return [x0 + TIP_T * math.sin(math.radians(a)) for a in (18, 32, 45, 57, 67, 76, 83, 88, 90)]


def wing_paint(w):
    """Camouflage above the chord line, light blue below (by position, not by winding)."""
    def fn(c, n):
        return "Mat_Camo" if c[2] >= chord_line_z(w, c[0], c[1]) else "Mat_Under_Blue"
    return fn


def build_wings():
    camo = wing_paint("Upper")
    g = HINGE_GAP
    eps = 1e-4
    # upper wing (right half; the left half is its mirror image)
    xs = [0.0, 0.12, 0.24, 0.33, 0.40, UP_CUT_HW] + stations(UP_CUT_HW, AIL_X0 - g, 0.26)[1:]
    rings = [_ring("Upper", x, 0.0, 1.0) for x in xs]
    ax = stations(AIL_X0 + g, WINGS["Upper"]["half"] - TIP_T, 0.22) + _tip_stations("Upper")
    for x in ax:
        rings.append(_ring("Upper", x, 0.0, _c_hinge("Upper", x, g)))
    up = paint(mk.weld(mk.loft(rings, None, cap_start=True)), camo)
    up.smooth_angle, up.uv_axis = 50.0, 2
    static("Wing_Upper_R", "Exterior", up)
    static("Wing_Upper_L", "Exterior", up.mirrored_x())
    ail_x = [AIL_X0 + g + eps] + ax[1:]
    arings = [_ring("Upper", x, _c_hinge("Upper", x, -g), 1.0) for x in ail_x]
    ail = paint(mk.weld(mk.loft(arings, None, cap_start=True)), camo)
    ail.smooth_angle, ail.uv_axis = 50.0, 2

    def hinge_pt(x):
        c = _c_hinge("Upper", x, 0.0)
        return (x, AIL_HINGE_Y, (wing_pt("Upper", x, c, True)[2] + wing_pt("Upper", x, c, False)[2]) / 2)

    h0, h1 = hinge_pt(AIL_X0), hinge_pt(WINGS["Upper"]["half"] - 0.20)
    h1 = (h1[0], h1[1], h0[2])  # flat wing: the hinge line is level
    aft = (0.0, -1.0, 0.0)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a, b = (sx * h0[0], h0[1], h0[2]), (sx * h1[0], h1[1], h1[2])
        pivot(f"Aileron_{side}", "Exterior", a, ail if sx > 0 else ail.mirrored_x(),
              hinge_axes=hinge_frame((1.0, 0.0, 0.0), aft))
        CONTROLS.append(dict(node=f"Aileron_{side}", kind="aileron", surface=f"Wing_Upper_{side}",
                             positive="trailing_edge_down", min_deg=-20.0, max_deg=20.0,
                             hinge=(a, b), command_sign=1.0 if sx > 0 else -1.0))

    # lower wing (right half)
    lx = [LO_ROOT_X, 0.50, 0.58, 0.64, 0.70, 0.73, 0.755, 0.775, 0.79, 0.797, LO_CUT_X]
    lx += stations(LO_CUT_X, WINGS["Lower"]["half"] - TIP_T, 0.26)[1:] + _tip_stations("Lower")
    lo = paint(mk.weld(mk.loft([_ring("Lower", x, 0.0, 1.0) for x in lx], None, cap_start=True)),
               wing_paint("Lower"))
    lo.smooth_angle, lo.uv_axis = 50.0, 2
    static("Wing_Lower_R", "Exterior", lo)
    static("Wing_Lower_L", "Exterior", lo.mirrored_x())

    # chequerboards [Ark.1 / Ark.6 skins, top view]: upper wing top surface near the tips,
    # lower wing undersides; 2 x 2 squares in a white border with a red outline
    rect = MUST["uv"]["chequer_wing"]

    def decal(w, x0, x1, y0, y1, upper, uv_rect, nu=14, nv=12):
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

    def sub(r, t0, t1):
        return (r[0], lerp(r[1], r[3], t0), r[2], lerp(r[1], r[3], t1))

    cx0, cx1, cy0, cy1 = 4.15, 5.80, -2.98, -1.33  # 1.65 m square [top view 4.1-5.84 m]
    yh_a, yh_w = AIL_HINGE_Y - g - 0.004, AIL_HINGE_Y + g + 0.004
    t_split_a = (yh_a - cy0) / (cy1 - cy0)
    t_split_w = (yh_w - cy0) / (cy1 - cy0)
    def flip(r):  # the port copy is a mirror image: swap u so the pattern itself is not mirrored
        return (r[2], r[1], r[0], r[3])

    for side, sx in (("R", 1.0), ("L", -1.0)):
        def put(m):
            return m if sx > 0 else m.mirrored_x()

        def rr(r):
            return r if sx > 0 else flip(r)

        on_wing = decal("Upper", cx0, cx1, yh_w, cy1, True, rr(sub(rect, t_split_w, 1.0)))
        on_ail = decal("Upper", cx0, cx1, cy0, yh_a, True, rr(sub(rect, 0.0, t_split_a)), nv=4)
        under = decal("Lower", 3.75, 5.25, -2.87, -1.37, False, rr(rect))
        static(f"Wing_Upper_{side}_Markings", "Exterior", put(on_wing), keep_normals=True)
        child_mesh(f"Aileron_{side}_Markings", f"Aileron_{side}", put(on_ail), keep_normals=True)
        static(f"Wing_Lower_{side}_Markings", "Exterior", put(under), keep_normals=True)

    # aileron horns (top and bottom) and their cables into the upper wing [booklet 28b]
    xh = 4.30
    yh = AIL_HINGE_Y - 0.06
    zt = wing_surface_z("Upper", xh, yh, True)
    zb = wing_surface_z("Upper", xh, yh, False)
    horn = merge([
        mk.plate([(0, 0), (0.06, 0), (0.015, 0.12), (-0.005, 0.12)], 0.004, "Mat_Steel",
                 origin=(xh, yh + 0.03, zt - 0.006), u=(0, -1, 0), v=(0, 0, 1)),
        mk.plate([(0, 0), (0.06, 0), (0.015, -0.12), (-0.005, -0.12)], 0.004, "Mat_Steel",
                 origin=(xh, yh + 0.03, zb + 0.006), u=(0, -1, 0), v=(0, 0, 1)),
    ])
    child_mesh("Aileron_R_Horn", "Aileron_R", horn)
    child_mesh("Aileron_L_Horn", "Aileron_L", horn.mirrored_x())
    yw = AIL_HINGE_Y + 0.55
    cab = merge([
        mk.tube((xh, yh + 0.02, zt + 0.11), (xh, yw, wing_surface_z("Upper", xh, yw, True) + 0.002),
                0.0018, 5, "Mat_Steel"),
        mk.tube((xh, yh + 0.02, zb - 0.11), (xh, yw, wing_surface_z("Upper", xh, yw, False) - 0.002),
                0.0018, 5, "Mat_Steel"),
    ])
    static("Cables_Aileron_R", "Exterior", cab)
    static("Cables_Aileron_L", "Exterior", cab.mirrored_x())


def spar_y(c):
    return LE_Y - c * CHORD


# ----------------------------------------------------------------------------------------------
# Fuselage
# ----------------------------------------------------------------------------------------------
def fus_hw(s):
    return interp(s, FUS_HW)


def fus_zt(s):
    return interp(s, FUS_ZT)


def fus_zb(s):
    return interp(s, FUS_ZB)


def fus_crown(s):
    return interp(s, FUS_CROWN)


def fus_r(s):
    return min(interp(s, FUS_R), 0.98 * fus_hw(s), 0.98 * (fus_zt(s) - fus_zb(s)) / 2)


N_FUS = 48


def _section(s, m):
    """Rounded-rectangle section with a crowned top, counter-clockwise from the right side: m points
    on each corner arc, 6 down each side (one at the sill strip's lower edge), 7 across top and
    bottom."""
    hw, zt, zb, r = fus_hw(s), fus_zt(s), fus_zb(s), fus_r(s)
    zc, hh = (zt + zb) / 2, (zt - zb) / 2
    zlo, zhi = zc - (hh - r), zc + (hh - r)
    zs = min(max(zt - NOSE_SILL_H, zlo + 0.3 * (zhi - zlo)), zhi - 0.002)
    side = [lerp(zlo, zs, k / 5) for k in range(1, 6)] + [lerp(zs, zhi, 0.5)]
    top = [lerp(hw - r, -(hw - r), k / 8) for k in range(1, 8)]
    cr = fus_crown(s)
    out = []
    for c, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(m):
            a = math.pi / 2 * (c + (k + 0.5) / m)
            out.append((sx * (hw - r) + r * math.cos(a), -s, zc + sz * (hh - r) + r * math.sin(a)))
        if c == 0:
            out += [(x, -s, zt + cr * (1.0 - (x / hw) ** 2)) for x in top]
        elif c == 1:
            out += [(-hw, -s, z) for z in reversed(side)]
        elif c == 2:
            out += [(-x, -s, zb) for x in top]
    return out + [(hw, -s, z) for z in side]


def fus_ring(s, n=N_FUS, s_bot=None):
    """Skin section at station s (n // 8 points per corner arc). With s_bot the ring is sheared:
    at station s along the top longerons, s_bot along the bottom ones, linear in height between."""
    m = max(2, n // 8)
    ring = _section(s, m)
    if s_bot is None or s_bot == s:
        return ring
    zt, zb = fus_zt(s), fus_zb(s)
    out = []
    for k, (_, _, z) in enumerate(ring):
        sk = lerp(s_bot, s, min(max((z - zb) / (zt - zb), 0.0), 1.0))
        out.append(_section(sk, m)[k])
    return out


def fus_x_at(s, z):
    """Half width of the skin at station s and height z."""
    zt, zb, hw, r = fus_zt(s), fus_zb(s), fus_hw(s), fus_r(s)
    zc, hh = (zt + zb) / 2, (zt - zb) / 2
    q = min(abs(z - zc), hh) - (hh - r)
    return hw if q <= 0.0 else hw - r + math.sqrt(max(r * r - q * q, 0.0))


def fus_z_at(s, x, top):
    """Height of the skin's top (or bottom) at station s and half width |x|."""
    zt, zb, hw, r = fus_zt(s), fus_zb(s), fus_hw(s), fus_r(s)
    zc, hh = (zt + zb) / 2, (zt - zb) / 2
    q = min(abs(x), hw) - (hw - r)
    d = hh if q <= 0.0 else hh - r + math.sqrt(max(r * r - q * q, 0.0))
    if not top:
        return zc - d
    return zc + d + fus_crown(s) * max(1.0 - (x / hw) ** 2, 0.0)


def nose_metal(s, z, nz):
    """True where the skin is the grey metal of the nose cap, top deck, sill strip or chin."""
    zt, zb = fus_zt(s), fus_zb(s)
    seam = lerp(NOSE_CAP_S[1], NOSE_CAP_S[0], (z - zb) / max(zt - zb, 1e-6))
    if s < seam:
        return True
    if s < NOSE_DECK_S and (nz > 0.55 or z > zt - NOSE_SILL_H):
        return True
    return s < NOSE_CHIN_S and nz < -0.55


# the nose rings are sheared (station at the top, station at the bottom) so that one of them is
# the slanted seam of the metal cap
FUS_STATIONS = [(FUS_S0, FUS_S0), (0.17, 0.17), (0.22, 0.24), (0.29, 0.35), (0.35, 0.48), NOSE_CAP_S,
                (0.48, 0.70), (0.58, 0.78), (0.70, 0.86), (0.82, 0.93), (0.95, 1.00), 1.10, 1.22, 1.30,
                1.38,
                1.55, 1.75, 1.95, 2.10, 2.25, 2.45, 2.65, 2.85, 3.10, 3.35, 3.65, 4.00, 4.40,
                4.80, 5.20, 5.60, 6.00, 6.40, 6.75, FUS_S1]


def _opening(s0, s1, hw, n=40):
    """Plan outline (x, y) of a crew opening: an ellipse (near-circular) from station s0 to s1."""
    cy, hl = -(s0 + s1) / 2, (s1 - s0) / 2
    return [(hw * math.cos(2 * math.pi * k / n), cy + hl * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def build_fuselage():
    def mat(c, n):
        s = -c[1]
        if nose_metal(s, c[2], n[2]):
            return "Mat_Metal_Grey"
        if n[2] < -0.55:
            return "Mat_Under_Blue"
        return "Mat_Camo"

    m = mk.loft([fus_ring(st[0], s_bot=st[1]) if isinstance(st, tuple) else fus_ring(st) for st in FUS_STATIONS],
                None, cap_start=True, cap_end=True)
    paint(outward(m, (0.0, -3.5, -0.1)), mat)
    m.smooth_angle = 30.0
    cuts = []
    e0, e1, ehw = ENGINE_OPENING
    eo = []
    for k in range(32):
        a = 2 * math.pi * k / 32
        eo.append((ehw * math.cos(a), -(e0 + e1) / 2 + (e1 - e0) / 2 * math.sin(a)))
    eo = [(math.copysign(min(abs(x) * 1.6, ehw), x), y) for x, y in eo]  # near-rectangular ends
    cuts.append(("cut", mk.loft([[(x, y, 0.20) for x, y in eo], [(x, y, 0.80) for x, y in eo]], None,
                                cap_start=True, cap_end=True)))
    for s0, s1 in COCKPITS.values():
        outline = _opening(s0, s1, COCKPIT_HW)
        zt = fus_zt((s0 + s1) / 2)
        rings = [[(x, y, zt - 0.22) for x, y in outline], [(x, y, zt + 0.35) for x, y in outline]]
        cuts.append(("cut", mk.loft(rings, None, cap_start=True, cap_end=True)))
    static("Fuselage", "Exterior", m, mods=[("solidify", 0.008, "Mat_Ply_Inner")] + cuts)
    MUST["cockpit_outline"] = {k: _opening(a, b, COCKPIT_HW) for k, (a, b) in COCKPITS.items()}

    # padded leather rolls around the openings [sheet 10c, 10f, 10g; museum photo]
    rolls = []
    for name, (s0, s1) in COCKPITS.items():
        path = []
        for x, y in _opening(s0 - 0.012, s1 + 0.012, COCKPIT_HW + 0.012, 36):
            path.append((x, y, fus_z_at(-y, x, True) + 0.010))
        path.append(path[0])
        path.append(path[1])
        rolls.append(mk.polytube(path, 0.024, 10, "Mat_Leather_Maroon", caps=False))
    static("Cockpit_Coamings", "Exterior", merge(rolls))

    # windscreens 23 (observer) and 23a (pilot): small curved celluloid screens [booklet 23/23a].
    # In plan each wraps the front of its opening just outside the leather roll (centre forward,
    # sides swept aft); the foot sits on the crowned deck, the top edge is level and leans aft.
    screens = []
    for name, w, h in (("Front", 0.42, 0.17), ("Rear", 0.46, 0.19)):
        s0, s1 = COCKPITS[name]
        cy, rr = -(s0 + s1) / 2, COCKPIT_HW + 0.045
        y_c = cy + rr
        z_top = fus_z_at(-y_c, 0.0, True) + 0.005 + h
        n = 12
        pts_lo, pts_hi = [], []
        for k in range(n + 1):
            x = w / 2 * (-1 + 2 * k / n)
            y = cy + rr * math.sqrt(1 - (x / rr) ** 2)
            pts_lo.append((x, y, fus_z_at(-y, x, True) + 0.005))
            pts_hi.append((x * 0.92, cy + rr * math.sqrt(1 - (x * 0.92 / rr) ** 2)
                           - h * math.tan(math.radians(28)), z_top))
        glass = mk.loft([pts_lo, pts_hi], "Mat_Celluloid", closed=False)
        frame = merge([mk.polytube(pts_lo, 0.006, 6, "Mat_Steel_Dark"),
                       mk.polytube(pts_hi, 0.005, 6, "Mat_Steel_Dark"),
                       mk.tube(pts_lo[0], pts_hi[0], 0.005, 6, "Mat_Steel_Dark"),
                       mk.tube(pts_lo[-1], pts_hi[-1], 0.005, 6, "Mat_Steel_Dark")])
        screens.append(merge([glass, frame]))
    static("Windscreen_Front", "Exterior", screens[0], keep_normals=True)
    static("Windscreen_Rear", "Exterior", screens[1], keep_normals=True)

    # nose: radial front plate 10e with the shaft opening, side louvres [side view, 10e]
    plate = merge([mk.lathe([(0.04, 0.0), (0.13, 0.0), (0.13, 0.008), (0.04, 0.008)],
                            (0.0, -FUS_S0 + 0.004, -0.02), (0, -1, 0), 24, "Mat_Metal_Grey")])
    for k in range(8):
        a = math.radians(45 * k)
        p0 = (0.05 * math.sin(a), -FUS_S0 + 0.002, -0.02 + 0.05 * math.cos(a))
        p1 = (0.12 * math.sin(a), -FUS_S0 + 0.002, -0.02 + 0.12 * math.cos(a))
        plate.add(mk.tube(p0, p1, 0.004, 5, "Mat_Steel_Dark"))
    static("Nose_Plate", "Exterior", plate)
    vents = []
    for s in (0.64, 0.87):
        z0, z1 = -0.33, -0.11
        x = fus_x_at(s, (z0 + z1) / 2) + 0.006
        vents.append(mk.box((x, -s, (z0 + z1) / 2), (0.012, 0.045, z1 - z0), "Mat_Steel_Dark"))
    v = merge(vents)
    static("Nose_Louvres_R", "Exterior", v)
    static("Nose_Louvres_L", "Exterior", v.mirrored_x())

    # step and hand-holds on the sides [side view: small fittings below the rear cockpit]
    step = mk.polytube([(fus_x_at(3.3, -0.45), -3.25, -0.45), (fus_x_at(3.3, -0.45) + 0.05, -3.25, -0.47),
                        (fus_x_at(3.3, -0.45) + 0.05, -3.40, -0.47), (fus_x_at(3.4, -0.45), -3.40, -0.45)],
                       0.007, 6, "Mat_Steel")
    static("Step_R", "Exterior", step)
    static("Step_L", "Exterior", step.mirrored_x())

    # fuselage markings [Ark.2: 10aL / 10aP; 3-view side views]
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
        out.append(side_decal(2.85, 3.47, -0.36, 0.26, uv["chequer"], sx))
        out.append(side_decal(2.38, 2.84, -0.15, 0.08, uv["ada"], sx))
    port.append(side_decal(2.44, 2.66, 0.07, 0.25, uv["figure"], -1.0, 4, 4))
    stbd.append(side_decal(2.50, 2.66, 0.09, 0.25, uv["portrait"], 1.0, 4, 4))
    port.append(side_decal(1.65, 2.17, -0.34, 0.16, uv["eye"], -1.0, 12, 10))
    port.append(side_decal(3.61, 5.01, -0.27, 0.07, uv["lettering"], -1.0, 16, 4))
    static("Fuselage_Markings_Port", "Exterior", merge(port), keep_normals=True)
    static("Fuselage_Markings_Starboard", "Exterior", merge(stbd), keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def smooth_outline(pts, i0, i1, sub=4):
    """pts with a Catmull-Rom curve through pts[i0..i1] (sub points per span); the plan points
    stay on the outline, only the facets between them are rounded."""
    out = list(pts[:i0])
    for i in range(i0, i1):
        p0, p1, p2, p3 = pts[max(i - 1, i0)], pts[i], pts[i + 1], pts[min(i + 2, i1)]
        for k in range(sub):
            s = k / sub
            out.append(tuple(0.5 * (2 * b + (-a + c) * s + (2 * a - 5 * b + 4 * c - d) * s * s
                                    + (-a + 3 * b - 3 * c + d) * s ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + list(pts[i1:])


def build_tail():
    g = HINGE_GAP

    def camo(c, n):
        return "Mat_Camo" if c[2] >= STAB_Z else "Mat_Under_Blue"

    stab = [(0.0, -4.90), (0.22, -4.93), (1.66, -6.80), (1.74, -6.89), (1.79, -6.95),
            (1.81, ELEV_HINGE_Y + g), (0.0, ELEV_HINGE_Y + g)]
    st = mk.lens_plate(stab, STAB_T, None, origin=(0, 0, STAB_Z), inset=0.03,
                       flat=lambda a, b: abs(a) < 1e-9)
    paint(st, camo)
    st.smooth_angle, st.uv_axis = 50.0, 2
    static("Stab_H_R", "Exterior", st)
    static("Stab_H_L", "Exterior", st.mirrored_x())
    elev = [(0.10, ELEV_HINGE_Y - g), (1.81, ELEV_HINGE_Y - g), (1.85, -7.08), (1.87, -7.18),
            (1.86, -7.28), (1.81, -7.39), (1.72, -7.48), (1.58, -7.54), (1.40, -7.56),
            (0.60, -7.53), (0.35, -7.50), (0.10, ELEV_HINGE_Y - 0.03)]
    elev = smooth_outline(elev, 1, 10)
    el = mk.lens_plate(elev, STAB_T * 0.85, None, origin=(0, 0, STAB_Z), inset=0.03)
    paint(el, camo)
    el.smooth_angle, el.uv_axis = 50.0, 2
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a = (sx * 0.10, ELEV_HINGE_Y, STAB_Z)
        b = (sx * 1.81, ELEV_HINGE_Y, STAB_Z)
        pivot(f"Elevator_{side}", "Exterior", a, el if sx > 0 else el.mirrored_x(),
              hinge_axes=hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        CONTROLS.append(dict(node=f"Elevator_{side}", kind="elevator", surface=f"Stab_H_{side}",
                             positive="trailing_edge_down", min_deg=-25.0, max_deg=25.0,
                             hinge=(a, b), command_sign=1.0))

    # fin 17 and rudder 19 [side view, Ark.3 templates 17 / 19]
    fin = [(-5.23, STAB_Z), (RUD_HINGE_Y + g, STAB_Z), (RUD_HINGE_Y + g, 1.17 + TAIL_DZ)]
    fm = mk.lens_plate(fin, 0.034, "Mat_Camo", origin=(0, 0, 0), u=(0, 1, 0), v=(0, 0, 1),
                       inset=0.02)
    fm.uv_axis = 0
    static("Stab_V", "Exterior", fm)
    H = RUD_HINGE_Y
    rud = [(y, z + TAIL_DZ) for y, z in (
        (H - g, 0.08), (H - g, 1.28), (-7.15, 1.31), (-7.27, 1.32), (-7.45, 1.29), (-7.58, 1.20),
        (-7.65, 1.08), (-7.66, 0.95), (-7.62, 0.55), (-7.57, 0.25), (-7.50, 0.12), (-7.38, 0.05),
        (-7.20, 0.04))]
    rud = smooth_outline(rud, 1, 12)
    rm = mk.lens_plate(rud, 0.036, "Mat_Camo", origin=(0, 0, 0), u=(0, 1, 0), v=(0, 0, 1),
                       inset=0.025)
    rm.uv_axis = 0
    pivot("Rudder", "Exterior", (0.0, H, 0.60 + TAIL_DZ), rm,
          hinge_axes=hinge_frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)))
    CONTROLS.append(dict(node="Rudder", kind="rudder", surface="Stab_V",
                         positive="trailing_edge_left", min_deg=-30.0, max_deg=30.0,
                         hinge=((0.0, H, 1.28 + TAIL_DZ), (0.0, H, 0.08 + TAIL_DZ)), command_sign=1.0))
    # rudder chequer on both sides [3-view, Ark.5 19a]
    rect = MUST["uv"]["chequer"]
    dec = []
    for sx in (-1.0, 1.0):
        s0, s1, z0, z1 = 7.10, 7.55, 0.60 + TAIL_DZ, 1.05 + TAIL_DZ

        def fn(i, j, sx=sx):
            t = i if sx < 0 else 1.0 - i
            return (sx * 0.021, -lerp(s0, s1, t), lerp(z0, z1, j))

        dec.append(mk.sheet(fn, 2, 2, "Mat_Markings",
                            lambda i, j: (lerp(rect[0], rect[2], i), lerp(rect[1], rect[3], j))))
    child_mesh("Rudder_Markings", "Rudder", merge(dec), keep_normals=True)

    # tail struts 20/20a under the tailplane, 20b above it to the fin [booklet assembly sheet]
    ts = []
    foot = (0.10, -6.30, fus_z_at(6.30, 0.10, False) + 0.01)
    for y in (-5.95, -6.50):
        ts.append(mk.strut((0.85, y, STAB_Z - 0.02), foot, 0.040, 0.016, 10, "Mat_Wood_Strut"))
    ts.append(mk.strut((0.85, -6.55, STAB_Z + 0.02), (0.02, -6.75, 0.86 + TAIL_DZ), 0.030, 0.012, 10,
                       "Mat_Wood_Strut"))
    t = merge(ts)
    static("Tail_Struts_R", "Exterior", t)
    static("Tail_Struts_L", "Exterior", t.mirrored_x())

    # control horns and cables
    eh = merge([
        mk.plate([(0, 0), (0.05, 0), (0.03, 0.11), (0.015, 0.11)], 0.004, "Mat_Steel",
                 origin=(0.30, ELEV_HINGE_Y - 0.01, STAB_Z + 0.015), u=(0, -1, 0), v=(0, 0, 1)),
        mk.plate([(0, 0), (0.05, 0), (0.03, -0.11), (0.015, -0.11)], 0.004, "Mat_Steel",
                 origin=(0.30, ELEV_HINGE_Y - 0.01, STAB_Z - 0.015), u=(0, -1, 0), v=(0, 0, 1)),
    ])
    child_mesh("Elevator_R_Horn", "Elevator_R", eh)
    child_mesh("Elevator_L_Horn", "Elevator_L", eh.mirrored_x())
    rh = merge([mk.plate([(0, -0.02), (0.12, -0.008), (0.12, 0.008), (0, 0.02)], 0.004, "Mat_Steel",
                         origin=(sx * 0.019, RUD_HINGE_Y - 0.03, 0.20 + TAIL_DZ), u=(sx, 0, 0), v=(0, 0, 1))
                for sx in (-1.0, 1.0)])
    child_mesh("Rudder_Horn", "Rudder", rh)
    cables = []
    for sx in (-1.0, 1.0):
        cables.append(mk.tube((sx * 0.31, ELEV_HINGE_Y - 0.03, STAB_Z + 0.12),
                              (sx * fus_x_at(4.70, 0.20), -4.70, 0.20), 0.0018, 5, "Mat_Steel"))
        cables.append(mk.tube((sx * 0.31, ELEV_HINGE_Y - 0.03, STAB_Z - 0.12),
                              (sx * fus_x_at(4.65, -0.20), -4.65, -0.20), 0.0018, 5, "Mat_Steel"))
        cables.append(mk.tube((sx * 0.14, RUD_HINGE_Y - 0.03, 0.20 + TAIL_DZ),
                              (sx * fus_x_at(4.75, 0.0), -4.75, 0.0), 0.0018, 5, "Mat_Steel"))
    static("Tail_Control_Cables", "Exterior", merge(cables))


# ----------------------------------------------------------------------------------------------
# Struts, cabane, bracing wires, gravity tank, radiator
# ----------------------------------------------------------------------------------------------
def _ferrules(p0, p1, r):
    d = mk.vnorm(mk.vsub(p1, p0))
    return merge([mk.tube(mk.vadd(p, mk.vmul(d, -0.03)), mk.vadd(p, mk.vmul(d, 0.03)), r, 8,
                          "Mat_Steel") for p in (mk.vadd(p0, mk.vmul(d, 0.05)),
                                                 mk.vsub(p1, mk.vmul(d, 0.05)))])


def wire(p0, p1, turnbuckle=True):
    parts = [mk.tube(p0, p1, 0.0021, 4, "Mat_Steel", caps=False)]
    if turnbuckle:
        d = mk.vnorm(mk.vsub(p1, p0))
        parts.append(mk.tube(mk.vadd(p0, mk.vmul(d, 0.06)), mk.vadd(p0, mk.vmul(d, 0.15)), 0.006, 6,
                             "Mat_Steel"))
    return merge(parts)


def under_upper(x, y, dz=-0.004):
    return (x, y, wing_surface_z("Upper", x, y, False) + dz)


def over_lower(x, y, dz=0.004):
    return (x, y, wing_surface_z("Lower", x, y, True) + dz)


def build_struts_and_wires():
    yf, yr = spar_y(SPAR_C[0]), spar_y(SPAR_C[1])
    # interplane struts 26a (front) / 26b (rear) inner, 26cd outer [front + side view]
    for nm, x in (("Inner", STRUT_X[0]), ("Outer", STRUT_X[1])):
        for pos, y in (("Front", yf), ("Rear", yr)):
            a, b = over_lower(x, y, -0.01), under_upper(x, y, 0.01)
            m = merge([mk.strut(a, b, 0.105, 0.040, 14, "Mat_Wood_Strut"), _ferrules(a, b, 0.024)])
            static(f"Strut_{nm}_{pos}_R", "Exterior", m)
            static(f"Strut_{nm}_{pos}_L", "Exterior", m.mirrored_x())

    # cabane 21 ("piramidka"): four struts from the upper longerons to the centre section
    cab = []
    tops = []
    for s_fus, y_w in ((1.28, -1.35), (2.12, -2.05)):
        base = (0.40, -s_fus, fus_z_at(s_fus, 0.40, True) - 0.01)
        top = under_upper(0.30, y_w, 0.01)
        tops.append((base, top))
        cab.append(mk.strut(base, top, 0.080, 0.032, 12, "Mat_Wood_Strut"))
        cab.append(_ferrules(base, top, 0.020))
    c = merge(cab)
    static("Cabane_R", "Exterior", c)
    static("Cabane_L", "Exterior", c.mirrored_x())

    # bracing: steel cable 4.2 mm with turnbuckles [3-view front + side view, web 4.2 mm]
    ws = []
    xi, xo = STRUT_X
    xr = LO_ROOT_X + 0.03
    for y in (yf, yr):
        ws.append(wire(over_lower(xi, y), under_upper(xo, y)))  # flying wire, outer bay
        ws.append(wire(over_lower(xo, y), under_upper(xi, y)))  # landing wire, outer bay
        ws.append(wire(over_lower(xr, y), under_upper(xi, y)))  # flying wire, inner bay
        ws.append(wire(over_lower(xi, y), under_upper(0.30, y)))  # landing wire, inner bay
    for x in (xi, xo):  # incidence wires between the front and rear struts
        ws.append(wire(over_lower(x, yf), under_upper(x, yr), False))
        ws.append(wire(over_lower(x, yr), under_upper(x, yf), False))
    w = merge(ws)
    static("Wires_R", "Exterior", w)
    static("Wires_L", "Exterior", w.mirrored_x())
    cw = []
    for base, top in tops:  # cross wires in the cabane planes
        cw.append(wire(base, (-top[0], top[1], top[2]), False))
        cw.append(wire((-base[0], base[1], base[2]), top, False))
    cw.append(wire(tops[0][0], tops[1][1], False))
    cw.append(wire((-tops[0][0][0],) + tops[0][0][1:], (-tops[1][1][0],) + tops[1][1][1:], False))
    static("Wires_Cabane", "Exterior", merge(cw))
    tw = []  # tail bracing wires from the fin to the tailplane (both sides)
    for sx in (-1.0, 1.0):
        tw.append(wire((sx * 0.015, -6.40, 0.70 + TAIL_DZ), (sx * 1.30, -6.40, STAB_Z + 0.02), False))
        tw.append(wire((sx * 1.30, -6.40, STAB_Z - 0.02), (sx * 0.12, -6.10,
                                                           fus_z_at(6.10, 0.12, False)), False))
    static("Wires_Tail", "Exterior", merge(tw))

    # gravity tank 22 under the centre section, with its feed pipe 22a [booklet 22, photo]
    zt = wing_surface_z("Upper", 0.0, -1.73, False) - 0.004
    # a rounded brass drum lying spanwise between the cabane struts [museum photo]
    tr = 0.085
    tank = merge([
        mk.tube((-0.30, -1.73, zt - tr), (0.30, -1.73, zt - tr), tr, 20, "Mat_Brass"),
        mk.tube((-0.21, -1.73, zt - tr), (-0.19, -1.73, zt - tr), tr + 0.006, 20, "Mat_Steel_Dark"),
        mk.tube((0.19, -1.73, zt - tr), (0.21, -1.73, zt - tr), tr + 0.006, 20, "Mat_Steel_Dark"),
        mk.polytube([(0.10, -1.73, zt - 2 * tr), (0.12, -1.95, 0.75), (0.20, -1.25, 0.30)], 0.009,
                    6, "Mat_Copper"),
    ])
    static("Gravity_Tank", "Exterior", tank)

    # radiator 27 ahead of the upper leading edge on V supports, pipes 27c / 27d to the engine
    cx, cy, cz = RAD_C
    w, d, h = RAD_SIZE
    rad = merge([
        mk.box((cx, cy, cz), (w, d, h), "Mat_Radiator_Core"),
        mk.box((cx, cy, cz + h / 2 + 0.02), (w + 0.03, d + 0.02, 0.04), "Mat_Black"),
        mk.box((cx, cy, cz - h / 2 - 0.02), (w + 0.03, d + 0.02, 0.04), "Mat_Black"),
        mk.box((cx - w / 2 - 0.012, cy, cz), (0.025, d + 0.02, h + 0.08), "Mat_Black"),
        mk.box((cx + w / 2 + 0.012, cy, cz), (0.025, d + 0.02, h + 0.08), "Mat_Black"),
        mk.tube((cx + 0.20, cy, cz + h / 2 + 0.04), (cx + 0.20, cy, cz + h / 2 + 0.06), 0.025, 10,
                "Mat_Brass"),
    ])
    static("Radiator", "Exterior", rad)
    sup = []
    for sx in (-1.0, 1.0):
        for dy in (0.05, -0.05):
            sup.append(mk.strut((sx * 0.24, cy + dy, cz - h / 2 - 0.04),
                                (sx * 0.30, cy + dy * 3.0, fus_z_at(-cy, 0.30, True) + 0.07),
                                0.035, 0.016, 8, "Mat_Wood_Strut"))
    static("Radiator_Supports", "Exterior", merge(sup))
    pipes = merge([
        # hot water from the front of the header up over the engine into the top tank [museum photo]
        mk.polytube([(0.20, cy + d / 2 + 0.02, cz + h / 2 - 0.03), (0.20, cy + 0.14, cz + h / 2 - 0.06),
                     (0.16, -0.70, 0.86), (0.08, -0.36, 0.72), (0.06, -0.30, 0.62)], 0.022, 10,
                    "Mat_Black"),
        mk.polytube([(-0.20, cy, cz - h / 2 - 0.04), (-0.22, cy - 0.02, 0.70), (-0.24, -1.20, 0.30),
                     (-0.20, -1.24, 0.14)], 0.022, 10, "Mat_Black"),
    ])
    static("Radiator_Pipes", "Exterior", pipes)


# ----------------------------------------------------------------------------------------------
# Undercarriage
# ----------------------------------------------------------------------------------------------
def build_gear():
    half = TRACK / 2
    knee = (0.82, AXLE_Y, AXLE_Z + 0.04)
    f_top = (0.36, -1.07, fus_z_at(1.07, 0.36, False) + 0.01)
    r_top = (0.36, -2.28, fus_z_at(2.28, 0.36, False) + 0.01)
    legs = [mk.strut(f_top, mk.vadd(knee, (0, 0.04, 0)), 0.075, 0.032, 14, "Mat_Wood_Strut"),
            mk.strut(r_top, mk.vadd(knee, (0, -0.04, 0)), 0.075, 0.032, 14, "Mat_Wood_Strut"),
            mk.box(knee, (0.05, 0.16, 0.08), "Mat_Metal_Grey"),
            mk.box(mk.vadd(f_top, (0, 0, -0.01)), (0.06, 0.10, 0.02), "Mat_Metal_Grey"),
            mk.box(mk.vadd(r_top, (0, 0, -0.01)), (0.06, 0.10, 0.02), "Mat_Metal_Grey")]
    leg = merge(legs)
    static("Gear_Legs_R", "Exterior", leg)
    static("Gear_Legs_L", "Exterior", leg.mirrored_x())
    kl, kr = (-knee[0], knee[1] + 0.04, knee[2]), (knee[0], knee[1] + 0.04, knee[2])
    static("Gear_Bracing_Wires", "Exterior", merge([
        wire((f_top[0], f_top[1], f_top[2]), kl, False),
        wire((-f_top[0], f_top[1], f_top[2]), kr, False)]))
    # spreader 13a: streamlined wooden fairing between the knees, ahead of the axle
    rings = []
    for x in (-0.80, -0.5, 0.0, 0.5, 0.80):
        ring = []
        for k in range(16):
            a = 2 * math.pi * k / 16
            ring.append((x, AXLE_Y + 0.06 + 0.11 * math.cos(a) - 0.03 * (1 - math.cos(a) ** 2),
                         AXLE_Z + 0.04 + 0.028 * math.sin(a)))
        rings.append(ring)
    sp = mk.loft(rings, "Mat_Wood_Strut", cap_start=True, cap_end=True)
    sp.smooth_angle = 50.0
    static("Axle_Fairing", "Exterior", sp)

    axle = merge([
        mk.tube((-half - 0.07, AXLE_Y, AXLE_Z), (half + 0.07, AXLE_Y, AXLE_Z), 0.024, 12,
                "Mat_Steel"),
    ] + [mk.torus((sx * xx, AXLE_Y, AXLE_Z + 0.02), (1, 0, 0), 0.05, 0.013, 14, 6, "Mat_Bungee")
         for sx in (-1, 1) for xx in (0.76, 0.79, 0.85, 0.88)])
    pivot("Gear_Axle", "Exterior", (0.0, AXLE_Y, AXLE_Z), axle,
          extras={"control": {"axis": "Y", "unit": "m", "min": 0.0, "max": AXLE_TRAVEL, "rest": 0.0,
                              "kind": "suspension_translation"}})

    # wheel 750 x 99: tyre, steel rim, wire spokes, hub [Ark.3 14*, 14a, Ark.6 14b, museum photo]
    rm = WHEEL_R - TYRE_R
    tyre = mk.torus((0, 0, 0), (1, 0, 0), rm, TYRE_R, 40, 12, "Mat_Rubber")
    r_in, r_out, wr = rm - 0.060, rm - 0.034, 0.032
    rim = mk.lathe([(r_in, -wr * 0.8), (r_out, -wr), (r_out, wr), (r_in, wr * 0.8),
                    (r_in, -wr * 0.8)], (0, 0, 0), (1, 0, 0), 40, "Mat_Metal_Grey", a1=359.999)
    hub = merge([
        mk.tube((-0.09, 0, 0), (0.09, 0, 0), 0.03, 12, "Mat_Steel"),
        mk.tube((-0.068, 0, 0), (-0.058, 0, 0), 0.055, 16, "Mat_Steel"),
        mk.tube((0.058, 0, 0), (0.068, 0, 0), 0.055, 16, "Mat_Steel"),
    ])
    spokes = []
    n_sp = 18
    for sgn in (-1.0, 1.0):
        for k in range(n_sp):
            a0 = 2 * math.pi * (k + (0.25 if sgn > 0 else 0.0)) / n_sp
            a1 = a0 + (0.40 if k % 2 == 0 else -0.40)
            p0 = (sgn * 0.063, 0.05 * math.sin(a0), 0.05 * math.cos(a0))
            p1 = (sgn * 0.012, (r_in + 0.002) * math.sin(a1), (r_in + 0.002) * math.cos(a1))
            spokes.append(mk.tube(p0, p1, 0.0018, 4, "Mat_Steel", caps=False))
    wheel = merge([tyre, rim, hub] + spokes)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * half, AXLE_Y, AXLE_Z)
        wm = wheel.copy() if sx > 0 else wheel.mirrored_x()
        wm.translate(o)
        pivot(f"Wheel_Main_{side}", "Gear_Axle", o, wm,
              extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        point(f"Pt_Gear_Contact_Main_{side}", (sx * half, AXLE_Y, AXLE_Z - WHEEL_R),
              extras={"gear": {"radius_m": WHEEL_R, "strut_travel_m": AXLE_TRAVEL,
                               "spring_axis": "+Y"}})

    # tail skid 15: ash skid with steel shoe, pivoted on a short pyramid, shock cord 15d
    sp_, st = SKID_PIVOT, SKID_TIP
    nose = (0.0, sp_[1] + 0.14, sp_[2] + 0.06)
    curl = (0.0, st[1] - 0.10, st[2] + 0.06)
    skid = merge([
        mk.obox(nose, st, 0.035, 0.045, "Mat_Wood_Strut", up=(0, 1, 0)),
        mk.obox(st, curl, 0.035, 0.040, "Mat_Wood_Strut", up=(0, 1, 0)),
        mk.obox(mk.vlerp(nose, st, 0.80), mk.vadd(st, (0, -0.01, -0.012)), 0.040, 0.020, "Mat_Steel",
                up=(0, 1, 0)),
        mk.tube((-0.03, sp_[1], sp_[2]), (0.03, sp_[1], sp_[2]), 0.008, 8, "Mat_Steel"),
    ])
    pivot("Tail_Skid", "Exterior", sp_, skid,
          extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 10.0, "rest": 0.0,
                              "kind": "suspension_rotation", "positive": "tip_up"}})
    mount = []
    for sx in (-1.0, 1.0):
        for y in (-6.12, -6.50):
            mount.append(mk.tube((sx * 0.08, y, fus_z_at(-y, 0.08, False) + 0.01),
                                 (sx * 0.025, sp_[1], sp_[2]), 0.010, 8, "Mat_Steel_Dark"))
    zs = lerp(sp_[2], st[2], (6.72 - (-sp_[1])) / ((-st[1]) - (-sp_[1])))  # skid height there
    zb = fus_z_at(6.72, 0.0, False)
    mount.append(mk.polytube([(0.0, -6.72, zb + 0.01), (0.0, -6.72, lerp(zb, zs, 0.5)),
                              (0.0, -6.70, zs + 0.04)], 0.012, 8, "Mat_Bungee"))
    static("Tail_Skid_Mount", "Exterior", merge(mount))
    point("Pt_Gear_Contact_Tail", (0.0, st[1], st[2] - 0.022),
          extras={"gear": {"radius_m": 0.0, "strut_travel_m": 0.06, "spring_axis": "+Y"}})


# ----------------------------------------------------------------------------------------------
# Engine bay: fixed Mercedes D.II inline six (only the propeller turns)
# ----------------------------------------------------------------------------------------------
def cyl_y(i):
    return -(CYL_S0 + CYL_PITCH * i)


def exhaust_path(y, n=12):
    """Centre line of one short exhaust stub: out sideways from the cylinder's port, a tight bend,
    then straight down, ending just above the cowl (museum photo img_0246). A cubic Bezier."""
    x_end = 0.27
    z_end = fus_z_at(-(y - 0.07), x_end, True) + 0.05
    p0, p1 = (0.06, y, 0.47), (0.20, y, 0.49)
    p2, p3 = (x_end, y - 0.04, 0.47), (x_end, y - 0.07, z_end)
    out = []
    for k in range(n + 1):
        t = k / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append(tuple(a * p0[i] + b * p1[i] + c * p2[i] + d * p3[i] for i in range(3)))
    return out


def build_engine():
    # crankcase on its bearers, propeller shaft housing [side view; booklet 11, 11a]
    case = merge([
        # kept inside the cowl: only the cylinders come out of it [museum photos]
        mk.box((0.0, -0.80, 0.09), (0.28, 1.00, 0.22), "Mat_Engine_Alu"),
        mk.box((0.0, -0.76, -0.04), (0.24, 0.98, 0.10), "Mat_Engine_Alu"),
        mk.tube((0.0, -0.16, 0.0), (0.0, -0.24, 0.0), 0.07, 16, "Mat_Engine_Alu"),
        mk.box((0.0, -0.24, 0.04), (0.18, 0.08, 0.18), "Mat_Engine_Alu"),
        mk.box((0.0, -1.31, 0.12), (0.24, 0.04, 0.22), "Mat_Engine_Alu"),
    ])
    case.smooth_angle = 25.0
    static("Engine_Crankcase", "Engine_Bay", case)
    bear = merge([mk.obox((sx * 0.17, -0.20, 0.0), (sx * 0.17, -1.32, 0.0), 0.05, 0.07,
                          "Mat_Wood_Ply") for sx in (-1.0, 1.0)])
    static("Engine_Bearers", "Engine_Bay", bear)

    # six separate steel cylinders with welded water jackets, overhead camshaft [11b-11g, 12]
    cyls = []
    for i in range(6):
        y = cyl_y(i)
        prof = [(0.050, 0.15), (0.066, 0.16), (0.070, 0.30), (0.070, 0.53), (0.064, 0.565),
                (0.040, 0.585), (0.001, 0.59)]
        cyls.append(mk.lathe(prof, (0.0, y, 0.0), (0, 0, 1), 18, "Mat_Engine_Steel", hint=(1, 0, 0)))
        cyls.append(mk.torus((0.0, y, 0.31), (0, 0, 1), 0.068, 0.006, 18, 4, "Mat_Steel"))
        cyls.append(mk.tube((0.035, y + 0.02, 0.58), (0.035, y + 0.02, 0.63), 0.010, 6, "Mat_Steel"))
        cyls.append(mk.tube((-0.035, y - 0.02, 0.58), (-0.035, y - 0.02, 0.63), 0.010, 6,
                            "Mat_Steel"))
        cyls.append(mk.tube((0.06, y + 0.035, 0.40), (0.09, y + 0.035, 0.40), 0.012, 6,
                            "Mat_Brass"))  # spark plug
        cyls.append(mk.box((0.0, y, 0.645), (0.10, 0.09, 0.03), "Mat_Engine_Steel"))  # rockers
    cyls.append(mk.tube((0.0, -0.30, 0.665), (0.0, -1.28, 0.665), 0.026, 10, "Mat_Engine_Alu"))
    cyls.append(mk.tube((0.0, -1.28, 0.665), (0.0, -1.30, 0.20), 0.020, 8, "Mat_Engine_Alu"))
    cylm = merge(cyls)
    cylm.smooth_angle = 40.0
    static("Engine_Cylinders", "Engine_Bay", cylm)

    # water header 12d along the right side of the heads, outlet towards the radiator
    hd = [mk.tube((0.08, -0.32, 0.55), (0.08, -1.24, 0.55), 0.020, 10, "Mat_Metal_Grey")]
    for i in range(6):
        hd.append(mk.tube((0.04, cyl_y(i), 0.55), (0.08, cyl_y(i), 0.55), 0.012, 6, "Mat_Metal_Grey"))
    hd.append(mk.polytube([(0.08, -0.32, 0.55), (0.07, -0.30, 0.60), (0.06, -0.30, 0.62)], 0.020, 8,
                          "Mat_Metal_Grey"))
    static("Engine_Water_Header", "Engine_Bay", merge(hd))

    # exhaust stubs on the right side, curving down and aft [booklet "prawa strona", museum photo]
    ex = []
    for i in range(6):
        y = cyl_y(i)
        # short stubs: out of the head, a tight bend, down to just above the cowl [museum photos]
        ex.append(mk.polytube(exhaust_path(y), 0.026, 10, "Mat_Exhaust"))
    # the spec's structure notes put the exhaust under Exterior (it is outside the nose)
    static("Exhaust", "Exterior", merge(ex))
    y3 = cyl_y(3)
    MUST["exhaust_end"] = exhaust_path(y3)[-1]

    # induction on the left side: carburettor and two T manifolds 12a / 12b [booklet "lewa strona"]
    ind = [mk.box((-0.20, -0.86, 0.08), (0.10, 0.14, 0.16), "Mat_Engine_Alu")]
    for i0 in (0, 3):
        ya, yb = cyl_y(i0), cyl_y(i0 + 2)
        ym = (ya + yb) / 2
        ind.append(mk.tube((-0.10, ya, 0.47), (-0.10, yb, 0.47), 0.022, 10, "Mat_Engine_Alu"))
        for i in range(i0, i0 + 3):
            ind.append(mk.tube((-0.10, cyl_y(i), 0.47), (-0.05, cyl_y(i), 0.47), 0.016, 8,
                               "Mat_Engine_Alu"))
        ind.append(mk.polytube([(-0.10, ym, 0.47), (-0.15, ym, 0.35), (-0.18, ym, 0.22),
                                (-0.20, -0.86, 0.16)], 0.020, 8, "Mat_Engine_Alu"))
    static("Engine_Intake", "Engine_Bay", merge(ind))

    # two magnetos at the rear, water pump, fuel line [booklet 12h-12j]
    acc = [mk.box((sx * 0.13, -1.38, 0.20), (0.08, 0.14, 0.10), "Mat_Black") for sx in (-1, 1)]
    acc.append(mk.tube((-0.12, -1.30, 0.05), (-0.12, -1.40, 0.05), 0.045, 12, "Mat_Engine_Alu"))
    for sx in (-1, 1):
        acc.append(mk.polytube([(sx * 0.13, -1.38, 0.25), (sx * 0.10, -1.20, 0.42),
                                (sx * 0.05, cyl_y(5), 0.45)], 0.004, 5, "Mat_Black"))
    static("Engine_Accessories", "Engine_Bay", merge(acc))

    # propeller 29: two-blade laminated wood, fixed pitch, right-hand tractor
    R = PROP_DIAMETER / 2
    pitch = 2.45
    st = [0.10, 0.16, 0.24, 0.35, 0.50, 0.65, 0.78, 0.88, 0.95, 0.985, 1.0]
    chord = [0.12, 0.14, 0.18, 0.22, 0.24, 0.225, 0.195, 0.155, 0.11, 0.06, 0.014]
    thick = [0.10, 0.09, 0.065, 0.045, 0.032, 0.025, 0.019, 0.015, 0.011, 0.008, 0.004]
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
        mk.tube((0, -0.075, 0), (0, 0.065, 0), 0.10, 20, "Mat_Wood_Prop"),
        mk.tube((0, 0.065, 0), (0, 0.075, 0), 0.09, 20, "Mat_Steel"),
        mk.tube((0, -0.085, 0), (0, -0.075, 0), 0.09, 20, "Mat_Steel"),
        mk.tube((0, 0.075, 0), (0, 0.10, 0), 0.032, 8, "Mat_Steel"),
    ])
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        p = (0.065 * math.sin(a), 0.075, 0.065 * math.cos(a))
        hub.add(mk.tube(p, mk.vadd(p, (0, 0.012, 0)), 0.008, 6, "Mat_Steel"))
    po = (0.0, -0.10, 0.0)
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
    point("Pt_Eye", EYE_REAR)
    point("Pt_Eye_Observer", EYE_FRONT)
    point("Pt_Head_Pivot", (EYE_REAR[0], EYE_REAR[1] - 0.09, EYE_REAR[2] - 0.10))
    point("Pt_Cam_Chase", (0.0, -16.0, 3.2))
    point("Pt_Cam_Tail", (0.0, -8.3, 1.6))
    point("Pt_Cam_Wing_R", (5.6, -1.8, UP_Z + 0.35))
    point("Pt_Cam_Wing_L", (-5.6, -1.8, UP_Z + 0.35))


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
    build_struts_and_wires()
    build_gear()
    build_engine()
    build_points()
    import cockpit

    cockpit.build_cockpit()

    # mass budget: kg per item; cg and box measured from the named nodes unless given.
    # centreline=True: the item's small lateral offset (exhaust on the right, intake and throttle on
    # the left) is neglected so that the aircraft's mirror plane stays x = 0; build.py reports the
    # neglected lateral offset of the whole aircraft.
    # Empty 720 kg [plan, booklet]; every split below is ASSUMED (README "Mass budget").
    B = MASS_BUDGET
    B.append(dict(part="engine_mercedes_d2_dry", kg=212.0,
                  nodes=["Engine_Crankcase", "Engine_Cylinders", "Engine_Intake",
                         "Engine_Accessories", "Engine_Water_Header"], centreline=True))
    B.append(dict(part="propeller", kg=18.0, nodes=["Prop_1_Mesh"]))
    B.append(dict(part="radiator_coolant_pipes", kg=35.0, nodes=["Radiator", "Radiator_Pipes",
                                                               "Radiator_Supports"], centreline=True))
    B.append(dict(part="exhaust_bearers_nose", kg=15.0, nodes=["Exhaust", "Engine_Bearers",
                                                              "Nose_Plate"], centreline=True))
    B.append(dict(part="fuselage_structure", kg=175.0, nodes=["Fuselage"]))
    B.append(dict(part="upper_wing_ailerons", kg=75.0,
                  nodes=["Wing_Upper_L", "Wing_Upper_R", "Aileron_L_Mesh", "Aileron_R_Mesh"]))
    B.append(dict(part="lower_wing", kg=60.0, nodes=["Wing_Lower_L", "Wing_Lower_R"]))
    B.append(dict(part="struts_cabane_wires", kg=25.0,
                  nodes=["Strut_Inner_Front_L", "Strut_Inner_Front_R", "Strut_Outer_Front_L",
                         "Strut_Outer_Front_R", "Strut_Inner_Rear_L", "Strut_Inner_Rear_R",
                         "Strut_Outer_Rear_L", "Strut_Outer_Rear_R", "Cabane_L", "Cabane_R",
                         "Wires_L", "Wires_R"]))
    B.append(dict(part="tailplane_elevators", kg=14.0,
                  nodes=["Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh"]))
    B.append(dict(part="fin_rudder", kg=7.0, nodes=["Stab_V", "Rudder_Mesh"]))
    B.append(dict(part="undercarriage", kg=45.0,
                  nodes=["Gear_Legs_L", "Gear_Legs_R", "Axle_Fairing", "Gear_Axle_Mesh",
                         "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh"]))
    B.append(dict(part="tail_skid", kg=4.0, nodes=["Tail_Skid_Mesh", "Tail_Skid_Mount"]))
    B.append(dict(part="tanks_empty", kg=15.0, nodes=["Fuel_Tank_Main", "Gravity_Tank"], centreline=True))
    B.append(dict(part="seats_controls_instruments", kg=20.0,
                  nodes=["Seat_Front", "Seat_Rear", "Ctl_Column_Front_Mesh", "Ctl_Column_Rear_Mesh",
                         "Instrument_Panel"], centreline=True))
    MUST["empty_parts"] = len(B)
    B.append(dict(part="pilot", kg=80.0, cg=(0.0, -2.92, -0.05), size=(0.45, 0.60, 0.95)))
    B.append(dict(part="observer", kg=80.0, cg=(0.0, -1.84, -0.07), size=(0.45, 0.60, 0.95)))
    B.append(dict(part="fuel_146_l", kg=105.0, nodes=["Fuel_Tank_Main", "Gravity_Tank"], centreline=True))
    B.append(dict(part="oil_13_l", kg=12.0, cg=(0.0, -0.80, -0.10), size=(0.24, 0.6, 0.10)))
    B.append(dict(part="equipment", kg=15.0, cg=(0.0, -2.30, -0.30), size=(0.5, 0.5, 0.3)))

    # collision primitives, measured from these nodes by build.py
    C = COLLIDERS
    C.append(dict(name="COL_Fuselage_capsule", shape="capsule", nodes=["Fuselage"]))
    C.append(dict(name="COL_Wing_Upper_R_box", shape="box", nodes=["Wing_Upper_R", "Aileron_R_Mesh"]))
    C.append(dict(name="COL_Wing_Upper_L_box", shape="box", nodes=["Wing_Upper_L", "Aileron_L_Mesh"]))
    C.append(dict(name="COL_Wing_Lower_R_box", shape="box", nodes=["Wing_Lower_R"]))
    C.append(dict(name="COL_Wing_Lower_L_box", shape="box", nodes=["Wing_Lower_L"]))
    C.append(dict(name="COL_StabH_box", shape="box",
                  nodes=["Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh"]))
    C.append(dict(name="COL_StabV_box", shape="box", nodes=["Stab_V", "Rudder_Mesh"]))
    # the engine; the propeller is a part of its own
    C.append(dict(name="COL_Nose_box", shape="box",
                  nodes=["Engine_Crankcase", "Engine_Cylinders"]))
    C.append(dict(name="COL_Radiator_box", shape="box", nodes=["Radiator"]))
    C.append(dict(name="COL_Gear_box", shape="box",
                  nodes=["Gear_Legs_L", "Gear_Legs_R", "Axle_Fairing", "Gear_Axle_Mesh",
                         "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh"]))
    return NODES
