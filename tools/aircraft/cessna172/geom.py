"""Geometry of the Cessna 172S Skyhawk SP (cessna172): parts, pivots, points, mass budget, colliders.

Pure Python on top of lib/meshkit.py (no bpy). Authoring frame: +X right wing, +Y nose, +Z up,
metres. Datum: the lower front face of the firewall (the type certificate's datum); a station
("arm") A is the distance aft of it, so y = -A. z = 0 is the ground under the fully extended
tyres. build.py moves the origin to the centre of mass; the glTF has nose -Z, up +Y.

Sources are named next to each number; see README.md "Numbers and sources". Values taken from
the POH three-view (reference/poh172s_fig1-1_*.png) carry the pixel table they come from.
"""

import math

from lib import meshkit as mk
from lib.meshkit import interp, lerp, merge

AIRCRAFT_ID = "cessna172"
AIRCRAFT_NAME = "Cessna 172S Skyhawk SP (Lycoming IO-360-L2A), SP-KWD"
SCHEMA = 1
IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

# ----------------------------------------------------------------------------------------------
# Published numbers (TCDS EASA IM.A.051 section 2, POH 172SPHAUS-00) and calibration of the
# POH three-view
# ----------------------------------------------------------------------------------------------
SPAN = 10.9982  # TCDS, 36.08 ft (POH figure 1-1: 36'-1")
LENGTH_POH = 8.28  # POH figure 1-1: 27'-2" (TCDS: 8.205 m)
WING_AREA_REF = 16.3045  # TCDS (POH: 174 ft2 = 16.17 m2)
MAX_TAKEOFF_KG = 1156.66  # TCDS 2550 lb
EMPTY_KG = 754.3  # POH standard empty weight 1663 lb
HALF = SPAN / 2

# side-view pixels of the POH figure 1-1 sheet 2 crop (x 150.., y 250..): horizontal scale from
# the 65 in wheel base and the 27'-2" length (156.3 px/m); the same scale is used vertically
# (prop diameter 76 in = 293 px agrees to 3 %); ground at y = 488.
PX_M = 0.0064
X0_PX, ARM0 = 42, -1.274  # spinner tip


def A(xp):
    """Arm (m aft of the datum) of a side-view pixel column."""
    return ARM0 + (xp - X0_PX) * PX_M


def Z(yp):
    """Height above the ground (m) of a side-view pixel row."""
    return (488 - yp) * PX_M


# ----------------------------------------------------------------------------------------------
# Wing: plan view of the POH three-view (129.6 px/m, centre 770), NACA 2412
# ----------------------------------------------------------------------------------------------
KINK = 2.55  # m, end of the constant-chord inner panel (plan view px 440)
ROOT_LE = 0.64  # arm of the leading edge at the root: MAC leading edge 25.9 in = 0.658 m (TCDS)
ROOT_CHORD = 1.625  # 64 in (thesis / POH-consistent), plan view 210 px
TIP_CHORD = 1.13
TIP_LE_SHIFT = 0.115  # leading edge sweeps aft by this much from the kink to the tip (plan view)
INCIDENCE = 1.5  # deg at the root, constant to the kink [verify]
WASHOUT = 3.0  # deg, kink -> tip, linear [verify: twist 1.5 / -1.5 in the cited thesis]
DIHEDRAL = 1.7  # deg [verify: 1 deg 44 min in the cited sheet]
WING_ZC = 1.92  # chord line height at the root (upper surface at the roof, 2.04 m)
NACA_M, NACA_P, NACA_T = 0.02, 0.4, 0.12  # NACA 2412
TIP_ROUND = 0.32  # m over which the tip closes (thickness ~ sqrt(1 - u^2))
TIP_DROOP = 0.06  # m, droop of the closing tip (the cuffed, drooped tip of the photos)
AIL_X = (2.60, 5.30)  # aileron span (plan view px 440..85)
AIL_HINGE = 0.745
FLAP_X = (0.52, 2.50)  # flap span (plan view px 705..440)
FLAP_HINGE = 0.70
HINGE_GAP = 0.008
N_AF = 28

# Tail (plan and side view)
STAB_HALF = 1.725  # 11'-4" span
STAB_Z = Z(362)
STAB_LE_ROOT, STAB_LE_TIP = 5.06, 5.45
STAB_HINGE = 5.80
STAB_TE_ROOT, STAB_TE_TIP = 6.36, 6.13
STAB_TC = 0.10
ELEV_TRIM_X = (0.12, 0.85)  # trim tab span on the right elevator
FIN_BASE_Z = Z(268)
FIN_TOP_Z = Z(125)
FIN_LE_BASE, FIN_LE_TOP = A(1062), A(1215)
FIN_TE_BASE, FIN_TE_TOP = A(1262), A(1337)
RUD_HINGE_BASE, RUD_HINGE_TOP = A(1176), A(1262)
FIN_TC = 0.09

# Propeller McCauley 1A170E/JHA7660: 76 in, fixed pitch
PROP_D = 1.93  # TCDS: not over 76 in (1.9304 m), not under 75 in
PROP_ARM = -0.90
THRUST_Z = Z(293)  # spinner axis: centre of the cowl front; POH prop ground clearance 11.25 in -> 1.25 m
# Landing gear: wheel base 65 in = 1.651 m (POH), track 8'4.5" = 2.553 m (POH three-view note),
# tyres 5.00-5 nose, 6.00-6 main (TCDS)
WHEEL_R_MAIN = 0.1930  # 6.00-6: overall diameter 15.2 in
WHEEL_R_NOSE = 0.1600  # 5.00-5: overall diameter 12.6 in
TRACK = 2.553
MAIN_ARM = 1.486  # 58.5 in: main wheel arm of the 172S weight-and-balance sheet [POH; nose arm -6.5 in]
NOSE_ARM = MAIN_ARM - 1.651
GEAR_TRAVEL_MAIN = 0.10
GEAR_TRAVEL_NOSE = 0.15

EYE_PILOT = (-0.26, -1.12, 1.46)  # arm 1.12, left seat [derive]
EPS = 1e-6
MUST = {}

# ----------------------------------------------------------------------------------------------
# Registries
# ----------------------------------------------------------------------------------------------
NODES = {}
MASS_BUDGET = []
CONTROLS = []
COLLIDERS = []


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
    if mesh is not None:
        node(name + "_Mesh", name, "mesh", origin=origin, axes=axes, mesh=mesh, **kw)
    return name


def child_mesh(name, pivot_name, mesh, **kw):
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
    if mk.vcross(h, t)[2] > 0:
        h = mk.vmul(h, -1.0)
    return hinge_frame(h, t)


def stations(a, b, step):
    n = max(1, int(round((b - a) / step)))
    return [a + (b - a) * k / n for k in range(n + 1)]


def face_info(m, i):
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
    for i in range(len(m.f)):
        c, n = face_info(m, i)
        m.fm[i] = fn(c, n)
    return m


# ----------------------------------------------------------------------------------------------
# Wing
# ----------------------------------------------------------------------------------------------
def _yt(c):
    c = min(max(c, 0.0), 1.0)
    return 5 * (0.2969 * math.sqrt(c) - 0.1260 * c - 0.3516 * c * c + 0.2843 * c ** 3
                - 0.1036 * c ** 4)  # -0.1036: closed trailing edge


def _camber(c, m=NACA_M, p=NACA_P):
    if c < p:
        return m / p ** 2 * (2 * p * c - c * c)
    return m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * c - c * c)


def wing_le(x):
    ax = abs(x)
    return ROOT_LE + TIP_LE_SHIFT * max(ax - KINK, 0.0) / (HALF - KINK)


def wing_te(x):
    ax = abs(x)
    base = ROOT_LE + ROOT_CHORD
    tip_te = ROOT_LE + TIP_LE_SHIFT + TIP_CHORD
    return base + (tip_te - base) * max(ax - KINK, 0.0) / (HALF - KINK)


def _tip_u(ax):
    x0 = HALF - TIP_ROUND
    return 0.0 if ax <= x0 else min((ax - x0) / TIP_ROUND, 1.0)


def wing_twist(x):
    ax = abs(x)
    return INCIDENCE - WASHOUT * max(ax - KINK, 0.0) / (HALF - KINK)


def wing_ref_z(x):
    ax = abs(x)
    u = _tip_u(ax)
    return WING_ZC + ax * math.tan(math.radians(DIHEDRAL)) - TIP_DROOP * u * u


def wing_pt(x, c, upper, dz=0.0):
    """Point of the wing at span x, chord fraction c (0 = leading edge), upper or lower surface."""
    ax = abs(x)
    u = _tip_u(ax)
    le, te = wing_le(ax), wing_te(ax)
    chord = te - le
    mid = le + 0.5 * chord
    cs = (1.0 - u ** 4) ** 0.25  # planform closes like a rounded square
    k = math.sqrt(max(1.0 - u * u, 0.0))  # thickness closes like sqrt(1 - u^2)
    eff = chord * cs
    s = mid - eff / 2 + c * eff
    t = NACA_T * _yt(c) * 2.0 * eff * k
    zc = _camber(c) * eff * k + (t / 2 if upper else -t / 2)
    s_ref = mid - eff / 2 + 0.25 * eff
    a = math.radians(wing_twist(ax))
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


def _cs(c0, c1, n=N_AF):
    return [c0 + (c1 - c0) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]


def _ring(x, c0, c1, n=N_AF):
    cs = _cs(c0, c1, n)
    up = [wing_pt(x, c, True) for c in cs]
    lo = [wing_pt(x, c, False) for c in reversed(cs)]
    if c0 < 1e-9:
        lo[-1] = wing_pt(x, 0.0, False)
        up[0] = lo[-1]
    return up + lo


def _tip_stations(x0):
    out = []
    for a in (10, 20, 30, 40, 50, 60, 70, 78, 84, 88, 90):
        out.append(x0 + (HALF - x0) * math.sin(math.radians(a)))
    return out


def wing_paint(c, n):
    return "Mat_White"


def _hinge_pt(x, c):
    a, b = wing_pt(x, c, True), wing_pt(x, c, False)
    return (x, a[1], (a[2] + b[2]) / 2)


def build_wing():
    g = HINGE_GAP
    xr = 0.0  # the panels meet on the centre line (inside the fuselage), so the measured area is the gross wing
    flap_a, flap_b = FLAP_X
    ail_a, ail_b = AIL_X
    # wing box: full chord inboard, cut at the hinge lines over the flaps and ailerons
    spec = [(xr, 1.0), (flap_a - g, 1.0), (flap_a + g, FLAP_HINGE - g), (flap_b - g, FLAP_HINGE - g),
            (flap_b + g, 1.0), (ail_a - g, 1.0), (ail_a + g, AIL_HINGE - g),
            (ail_b - g, AIL_HINGE - g), (ail_b + g, 1.0)]
    xs_mid = [x for x in stations(ail_b + g, HALF - TIP_ROUND, 0.25)[1:]]
    rings = [_ring(x, 0.0, c1) for x, c1 in spec]
    rings += [_ring(x, 0.0, 1.0) for x in xs_mid]
    rings += [_ring(x, 0.0, 1.0) for x in _tip_stations(HALF - TIP_ROUND)[:-1]]
    rings.append([wing_pt(HALF, 0.5, True)] * len(rings[0]))
    # inner panels need more stations for a smooth dihedral/twist: subdivide the long runs
    w = mk.weld(mk.loft(rings, "Mat_White", cap_start=True))
    w.smooth_angle, w.uv_axis = 40.0, 2
    static("Wing_R", "Exterior", w)
    static("Wing_L", "Exterior", w.mirrored_x())

    aft = (0.0, -1.0, 0.0)

    def control(name, kind, xa, xb, hinge_c, pos_up, mx, mn, mat="Mat_White", gap=g):
        xs = stations(xa + gap, xb - gap, 0.2)
        rings = [_ring(x, hinge_c + gap, 1.0) for x in xs]
        m = mk.weld(mk.loft(rings, mat, cap_start=True, cap_end=True))
        m.smooth_angle, m.uv_axis = 40.0, 2
        ha, hb = _hinge_pt(xa, hinge_c), _hinge_pt(xb, hinge_c)
        hd = mk.vsub(hb, ha)
        for side, sx in (("R", 1.0), ("L", -1.0)):
            a = (sx * ha[0], ha[1], ha[2])
            b = (sx * hb[0], hb[1], hb[2])
            hh = hd if sx > 0 else (hd[0], -hd[1], -hd[2])
            nm = f"{name}_{side}"
            pivot(nm, "Exterior", a, m if sx > 0 else m.mirrored_x(),
                  hinge_axes=hinge_frame(hh, aft))
            CONTROLS.append(dict(node=nm, kind=kind, surface=f"Wing_{side}",
                                 positive="trailing_edge_down", min_deg=mn, max_deg=mx,
                                 hinge=(a, b), command_sign=(1.0 if sx > 0 else -1.0)
                                 if kind == "aileron" else 1.0))

    # ailerons: 20 deg up / 15 deg down (TCDS), Frise-style offset hinge
    control("Aileron", "aileron", ail_a, ail_b, AIL_HINGE, True, 15.0, -20.0)
    # flaps: 0..30 deg (TCDS), single slotted
    control("Flap", "flap", flap_a, flap_b, FLAP_HINGE, False, 30.0, 0.0)


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def stab_le(x):
    return lerp(STAB_LE_ROOT, STAB_LE_TIP, abs(x) / STAB_HALF)


def stab_te(x):
    return lerp(STAB_TE_ROOT, STAB_TE_TIP, abs(x) / STAB_HALF)


def _stab_k(ax):
    x0 = STAB_HALF - 0.20
    if ax <= x0:
        return 1.0, 1.0
    u = min((ax - x0) / 0.20, 1.0)
    return (1.0 - u ** 4) ** 0.25, math.sqrt(max(1.0 - u * u, 0.0))


def stab_pt(x, arm, upper, dz=0.0):
    ax = abs(x)
    le, te = stab_le(ax), stab_te(ax)
    cs, k = _stab_k(ax)
    chord = max((te - le) * cs, 1e-6)
    mid = (le + te) / 2
    c = min(max((arm - (mid - chord / 2)) / chord, 0.0), 1.0)
    t = STAB_TC * _yt(c) * 2.0 * chord * k
    z = STAB_Z - 0.01 + (t / 2 if upper else -t / 2) + dz
    return (x, -(mid - chord / 2 + c * chord), z)


def _stab_ring(x, a0, a1, n=20):
    le, te = stab_le(x), stab_te(x)
    cs, _ = _stab_k(abs(x))
    chord = (te - le) * cs
    mid = (le + te) / 2
    lo, hi = mid - chord / 2, mid + chord / 2
    a0 = max(a0, lo)
    a1 = min(a1, hi)
    arms = [a0 + (a1 - a0) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]
    up = [stab_pt(x, a, True) for a in arms]
    dn = [stab_pt(x, a, False) for a in reversed(arms)]
    return up + dn


def fin_le(z):
    return lerp(FIN_LE_BASE, FIN_LE_TOP, (z - FIN_BASE_Z) / (FIN_TOP_Z - FIN_BASE_Z))


def fin_te(z):
    return lerp(FIN_TE_BASE, FIN_TE_TOP, (z - FIN_BASE_Z) / (FIN_TOP_Z - FIN_BASE_Z))


def rud_hinge(z):
    return lerp(RUD_HINGE_BASE, RUD_HINGE_TOP, (z - FIN_BASE_Z) / (FIN_TOP_Z - FIN_BASE_Z))


def _fin_k(z):
    z0 = FIN_TOP_Z - 0.16
    if z <= z0:
        return 1.0, 1.0
    u = min((z - z0) / 0.16, 1.0)
    return (1.0 - u ** 4) ** 0.25, math.sqrt(max(1.0 - u * u, 0.0))


def fin_pt(z, arm, side):
    """Point on the fin at height z, arm; side +1 = starboard (+X) skin."""
    le, te = fin_le(z), fin_te(z)
    cs, k = _fin_k(z)
    chord = max((te - le) * cs, 1e-6)
    mid = (le + te) / 2
    c = min(max((arm - (mid - chord / 2)) / chord, 0.0), 1.0)
    t = FIN_TC * _yt(c) * 2.0 * chord * k
    return (side * t / 2, -(mid - chord / 2 + c * chord), z)


def _fin_ring(z, a0, a1, n=20):
    le, te = fin_le(z), fin_te(z)
    cs, _ = _fin_k(z)
    chord = (te - le) * cs
    mid = (le + te) / 2
    lo, hi = mid - chord / 2, mid + chord / 2
    a0 = max(a0, lo)
    a1 = min(a1, hi)
    arms = [a0 + (a1 - a0) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]
    return [fin_pt(z, a, 1) for a in arms] + [fin_pt(z, a, -1) for a in reversed(arms)]


def build_tail():
    g = 0.006
    xs = stations(0.05, STAB_HALF - 0.20, 0.2) + [STAB_HALF - 0.20 + 0.20 * math.sin(math.radians(a))
                                                    for a in (20, 40, 60, 75, 85, 90)]
    # stabiliser: forward of the elevator hinge
    rings = [_stab_ring(x, 0.0, STAB_HINGE - g) for x in xs[:-1]]
    rings.append([stab_pt(STAB_HALF, (stab_le(STAB_HALF) + stab_te(STAB_HALF)) / 2, True)]
                 * len(rings[0]))
    st = mk.weld(mk.loft(rings, "Mat_White", cap_start=True))
    st.smooth_angle = 40.0
    static("Stab_H_R", "Exterior", st)
    static("Stab_H_L", "Exterior", st.mirrored_x())
    # elevators with the trim tab cut out of the right one
    aft = (0.0, -1.0, 0.0)
    hz = STAB_Z - 0.01
    for side, sx in (("R", 1.0), ("L", -1.0)):
        ex = [x for x in xs if x >= 0.05 - 1e-9]
        rings = [_stab_ring(x, STAB_HINGE + g, 9.0) for x in ex[:-1]]
        rings.append([stab_pt(STAB_HALF, (stab_le(STAB_HALF) + stab_te(STAB_HALF)) / 2, True)]
                     * len(rings[0]))
        if side == "R":
            # notch for the tab: elevator trailing edge cut back over the tab span
            pass
        em = mk.weld(mk.loft(rings, "Mat_White", cap_start=True))
        em.smooth_angle = 40.0
        a = (sx * 0.05, -STAB_HINGE, hz)
        b = (sx * STAB_HALF, -STAB_HINGE, hz)
        hd = (1.0, 0.0, 0.0)
        pivot(f"Elevator_{side}", "Exterior", a, em if sx > 0 else em.mirrored_x(),
              hinge_axes=hinge_frame(hd, aft))
        CONTROLS.append(dict(node=f"Elevator_{side}", kind="elevator", surface=f"Stab_H_{side}",
                             positive="trailing_edge_down", min_deg=-28.0, max_deg=23.0,
                             hinge=(a, b), command_sign=1.0))
    # elevator trim tab (right elevator inboard trailing edge)
    ta, tb = ELEV_TRIM_X
    tx = stations(ta, tb, 0.12)
    tl = 6.05
    rings = [_stab_ring(x, tl, 9.0, 8) for x in tx]
    tm = mk.weld(mk.loft(rings, "Mat_White", cap_start=True, cap_end=True))
    tm.smooth_angle = 40.0
    a = (ta, -tl, hz)
    b = (tb, -tl, hz)
    pivot("Trim_Elevator", "Exterior", a, tm, hinge_axes=hinge_frame((1.0, 0.0, 0.0), aft))
    CONTROLS.append(dict(node="Trim_Elevator", kind="trim_tab", surface="Stab_H_R",
                         positive="trailing_edge_down", min_deg=-22.0, max_deg=19.0,
                         hinge=(a, b), command_sign=1.0))

    # vertical stabiliser and rudder
    zs = stations(FIN_BASE_Z - 0.10, FIN_TOP_Z - 0.16, 0.12)
    zs += [FIN_TOP_Z - 0.16 + 0.16 * math.sin(math.radians(a)) for a in (20, 40, 60, 75, 85, 90)]
    rings = [_fin_ring(z, 0.0, rud_hinge(z) - g) for z in zs[:-1]]
    rings.append([fin_pt(FIN_TOP_Z, (fin_le(FIN_TOP_Z) + fin_te(FIN_TOP_Z)) / 2, 1)]
                 * len(rings[0]))
    fn = mk.weld(mk.loft(rings, "Mat_White", cap_start=True))
    fn.smooth_angle = 40.0
    static("Stab_V", "Exterior", fn)
    rz = [z for z in zs if z > FIN_BASE_Z - 0.02]
    rings = [_fin_ring(z, rud_hinge(z) + g, 9.0) for z in rz[:-1]]
    rings.append([fin_pt(FIN_TOP_Z, (fin_le(FIN_TOP_Z) + fin_te(FIN_TOP_Z)) / 2, 1)]
                 * len(rings[0]))
    rm = mk.weld(mk.loft(rings, "Mat_White", cap_start=True))
    rm.smooth_angle = 40.0
    za, zb = FIN_BASE_Z, FIN_TOP_Z
    ha = (0.0, -rud_hinge(za), za)
    hb = (0.0, -rud_hinge(zb), zb)
    hd = mk.vsub(ha, hb)  # hinge axis pointing down: positive = trailing edge left
    pivot("Rudder", "Exterior", ha, rm, hinge_axes=hinge_frame(mk.vmul(hd, -1.0), aft))
    CONTROLS.append(dict(node="Rudder", kind="rudder", surface="Stab_V",
                         positive="trailing_edge_left", min_deg=-17.7, max_deg=17.7,
                         hinge=(ha, hb), command_sign=1.0))
    # dorsal fairing, tail cone to fin
    dz = []
    for arm, z in ((A(700), Z(276)), (A(800), Z(276)), (A(900), Z(273)), (A(1000), Z(268)),
                   (FIN_LE_BASE + 0.05, FIN_BASE_Z + 0.04)):
        dz.append((arm, z))
    # beacon on the fin top, nav light on the rudder trailing edge
    static("Beacon", "Exterior", mk.sphere((0.0, -rud_hinge(FIN_TOP_Z) - 0.12, FIN_TOP_Z + 0.015),
                                         0.025, 10, 6, "Mat_Lamp_Red", scale=(0.7, 1.4, 1.0)))
    static("Nav_Light_Tail", "Exterior", mk.sphere((0.0, -fin_te(Z(150)) - 0.015, Z(150)), 0.022,
                                                   10, 6, "Mat_Lamp_White"))
    MUST["stab_hinge_z"] = hz


# ----------------------------------------------------------------------------------------------
# Assembly
# ----------------------------------------------------------------------------------------------
def build():
    """Fill the registries. MUST['uv'] / MUST['uv_dials'] (atlas rectangles) must be set first."""
    for k in ("uv", "uv_dials"):
        if k not in MUST:
            raise ValueError(f"geom.build: MUST['{k}'] (texture atlas rectangles) is not set")
    import cockpit
    import geom_body as B
    import geom_rest as R

    node("Aircraft", None)
    for g in ("Exterior", "Cockpit", "Engine_Bay"):
        node(g, "Aircraft")
    B.build_exterior_body()
    build_wing()
    build_tail()
    R.build_prop()
    R.build_engine()
    R.build_details()
    R.build_gear()
    cockpit.build_cockpit()
    R.build_points()
    R.build_budget()
