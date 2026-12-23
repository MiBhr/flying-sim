"""Bristol F.2B Fighter, Polish Air Force 20.48 / H1279 (Krakow museum exhibit), Hispano-Suiza nose.

build() fills the registries below. Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the front face of the propeller hub, Z = 0 on the thrust line (crankshaft axis),
    X = 0 on the centreline. A station s (metres aft of the datum) is y = -s.
build.py later re-bases everything to the centre of mass.

Calibration [plan] (README "Calibration"): J. Rozwadowski, "Modelarz" sheet (Bristol_F2B_Fighter.jpg),
scale bar 0..3 m = x 801..1009 px  ->  69.3 px/m, used for every view:
    side view:  x px -> drawing station sd = (x - 47) / 69.3   (47 = Falcon propeller hub front)
                y px -> z = (141 - y) / 69.3                    (141 = thrust line)
    front view: centreline x 455 (struts symmetric about it), wing tips x 33 / 862 (span 11.96)
    top view:   horizontal scale 69.3 px/m (span checks); its vertical direction is stretched and
                inconsistent with the side view (README): used only for half widths and planform shapes.
The drawing shows the Rolls-Royce Falcon nose; the aircraft built here has the Hispano-Suiza nose of
the museum exhibit and booklet (length 7.72 m against the drawing's 7.84 m with the Falcon nose):
the nose is NOSE_SHIFT shorter, every drawing station aft of the engine is s = sd - NOSE_SHIFT.
"""

import math

from lib import meshkit as mk
from lib.meshkit import Mesh, interp, lerp, merge

AIRCRAFT_ID = "bristol_f2b"
AIRCRAFT_NAME = "Bristol F.2B Fighter 20.48 (H1279), Polish Air Force 1920, Hispano-Suiza 300 hp"
SCHEMA = 1

IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

PX_M = 69.3
NOSE_SHIFT = 0.12  # [derive] 7.84 (drawing, Falcon nose) - 7.72 (booklet, Hispano version)


def S(x_px):
    """Side-view pixel x -> station of this (Hispano) aircraft."""
    return (x_px - 47.0) / PX_M - NOSE_SHIFT


def Z(y_px):
    return (141.0 - y_px) / PX_M


# ----------------------------------------------------------------------------------------------
# Dimensions
# ----------------------------------------------------------------------------------------------
LENGTH = 7.72  # [plan] booklet, Hispano version (drawing 7.84 with the Falcon nose)
SPAN = 11.97  # [plan] booklet; drawing front view 11.96
MAX_TAKEOFF_KG = 1370.0  # [plan] booklet, Hispano version
EMPTY_KG = 938.0  # [plan] booklet, Hispano version

# wings: equal span, equal chord, two bays [plan side + front view]
CHORD = 1.66  # [plan] side view upper 132..248 px, lower 163..278 px (web 5 ft 6 in = 1.68)
UP_LE_S, LO_LE_S = S(132), S(163)  # stagger 0.45 m [plan side view; web 1 ft 6 in = 0.46]
UP_LE_Z, LO_LE_Z = 0.94, -0.66  # [plan front view] chord lines at the root: y 318 / 429 px, hub y 383
INCIDENCE = 2.0  # [derive] side view chord line 2..2.5 deg; same for both wings (decalage not known)
DIHEDRAL = 2.8  # [plan front view] upper 12 px / lower 11 px over 241 px
HALF = SPAN / 2
LO_ROOT_X = 0.30  # lower wing panels start under the fuselage side [plan front view]
# raked elliptical tips [plan top view, both tips: LE straight to 0.62 m from the tip, then a quarter
# ellipse back to the outermost point on the aileron hinge line; a tighter quarter ellipse closes the TE]
TIP_LE_A, TIP_TE_A = 0.62, 0.40  # spanwise extent of the LE / TE curve
LE_CORNER_R = TIP_LE_A  # stations of the fixed-wing tip
TE_CORNER_R = TIP_TE_A  # stations of the aileron tip
UP_CUT_HW, UP_CUT_D = 0.55, 0.35  # trailing-edge cut-out of the upper centre section [plan top view]
AIL_X0 = 3.80  # inboard end of the ailerons [plan top view x 715 px]
AIL_C = 0.50  # aileron chord [plan top view 38 px, vertical scale]
HINGE_GAP = 0.008
STRUT_X = (2.23, 4.44)  # inner / outer interplane struts [plan front view, symmetric about x 455]
SPAR_C = (0.15, 0.65)  # front / rear spar, chord fractions (struts and wires attach there) [assumed]
# section E [plan, traced approx.]: thin cambered RAF-type section, ~7 % thick, flat-ish underside
AF_UP = [(0.0, 0.0), (0.0125, 0.020), (0.025, 0.030), (0.05, 0.044), (0.10, 0.062), (0.15, 0.072),
         (0.20, 0.078), (0.30, 0.082), (0.40, 0.080), (0.50, 0.073), (0.60, 0.063), (0.70, 0.050),
         (0.80, 0.035), (0.90, 0.019), (0.95, 0.010), (1.0, 0.0)]
AF_LO = [(0.0, 0.0), (0.0125, -0.009), (0.025, -0.011), (0.05, -0.011), (0.10, -0.008), (0.15, -0.005),
         (0.20, -0.003), (0.30, 0.0), (0.40, 0.002), (0.50, 0.003), (0.60, 0.003), (0.70, 0.003),
         (0.80, 0.002), (0.90, 0.001), (0.95, 0.0005), (1.0, 0.0)]

# fuselage [plan side view (z), sections A (s 0.47), B (s 1.80), C (s 2.16, top only), D (s 5.43),
# top view (half widths)]. Hispano nose ahead of the firewall [booklet radiator drawing 620b83bf, cover
# painting 86e97c93, photo eedaeb0d]: a FLAT upright radiator face, tall rounded rectangle (flat sides,
# flat top, rounded top corners r ~ 0.22, smaller rounded bottom corners), and a boxy cowl behind it at
# the full fuselage width and height. (The drawing's rounded nose is the Falcon's.)
FUS_S0, FUS_S1 = 0.16, 6.96  # radiator face .. tail post
FUS_ZT = [(0.16, 0.72), (1.20, 0.72),
          (1.80, 0.71), (2.16, 0.75), (2.45, 0.71), (2.62, 0.56), (2.80, 0.52), (S(310), Z(108)),
          (S(350), Z(113)), (S(400), Z(118)), (S(450), Z(125)), (S(500), Z(129)), (FUS_S1, 0.115)]
FUS_ZS = [(0.16, 0.50), (0.60, 0.48), (1.24, 0.30), (1.80, 0.30), (2.30, 0.36),
          (2.60, 0.47), (2.80, 0.48), (3.70, 0.45), (5.43, 0.28), (FUS_S1, 0.10)]
FUS_ZB = [(0.16, -0.45), (1.20, -0.455), (1.80, -0.46),
          (2.80, -0.455), (S(310), Z(172)), (S(350), Z(170)), (S(400), Z(167)), (S(450), Z(162)),
          (S(500), Z(156)), (FUS_S1, -0.13)]
FUS_BC = [(0.16, 0.10), (0.80, 0.10), (1.24, 0.03), (1.50, 0.0), (FUS_S1, 0.0)]
FUS_HW = [(0.16, 0.44), (0.47, 0.45), (1.80, 0.45), (2.90, 0.44),
          (3.70, 0.41), (4.50, 0.38), (5.43, 0.35), (6.20, 0.22), (FUS_S1, 0.05)]
FUS_E = [(0.16, 4.0), (0.60, 4.0), (1.24, 3.0), (1.80, 3.0), (2.60, 4.0), (FUS_S1, 4.0)]  # top arch
NOSE_S1 = 0.30  # nose ring / radiator shell ends [photo: front ring]
COWL_S1 = 1.24  # metal cowl ends at the firewall, fabric begins [plan structure view x 722 px]
PILOT_OPEN = (1.98, 2.62, 0.33)  # s0, s1, half width [plan top + structure view]
OBS_OPEN = (2.70, 3.38, 0.39)
RING_S, RING_R = 3.02, 0.37  # Scarff ring centre station, tube-centre radius [derive top view]

# tail [plan side view outline traced; top view planform]
STAB_Z = 0.0  # [plan side view y 140 px]
STAB_T = 0.045
ELEV_HINGE_S = 7.03
STAB_ROOT_LE_S = ELEV_HINGE_S - 0.68  # [plan top view 47 px]
ELEV_CHORD = 0.69  # [plan top view 48 px]; elevator TE = overall length 7.72
STAB_HALF = 2.09  # [plan top view: span 4.18]
STAB_TIP_X0 = 1.62  # tip rounding begins [plan top view]
RUD_HINGE_S = S(538)  # 6.965
# fin + rudder outline in side-view pixels [plan, traced]
FIN_TRACE = [(448, 125), (470, 108), (490, 97), (510, 88), (530, 82), (538, 80)]
RUD_TRACE = [(538, 80), (548, 79.5), (565, 85), (575, 95), (581, 110), (583, 125), (582, 140),
             (578, 152), (568, 162), (553, 168), (538, 169)]

# undercarriage [plan side + front view; wheel size web]
WHEEL_R = 0.380  # 760 x 95 mm [web, aircraftinvestigation.info]; drawn 0.72 m diameter
TYRE_R = 0.0475
AXLE_S, AXLE_Z = S(160), Z(232)  # [plan side view: wheel centre, r 26 px = 0.375 m]
TRACK = 1.69  # [plan front view: wheels x 395 / 512 px]
AXLE_TRAVEL = 0.06
SKID_PIVOT = (0.0, -S(449), Z(162))
SKID_TIP = (0.0, -S(462), Z(203))

# powerplant: Hispano-Suiza 8Fb, 90-degree V8 [plan booklet, web: bore 140, stroke 150]
PROP_DIAMETER = 2.80  # [plan side view: tips y 44 / 238 px]
PROP_S = 0.10  # blade plane (hub 0 .. 0.17)
BANK_S = (0.40, 1.02)  # cylinder block length 4 x 0.155 m [not visible: pitch assumed 155 mm]
BANK_DS = 0.035  # left bank set back against the right one (side-by-side connecting rods) [assumed]
BANK_ANGLE = 45.0
GUN_Z = 0.58  # Vickers bore axis, centreline, under the top cowl [web, photo]
GUN_S = (0.70, 2.15)  # muzzle .. back of the receiver (breech in the cockpit, photo)

EYE = (0.0, -2.45, 0.82)
EYE_OBS = (0.0, -3.05, 0.98)

MUST = {}  # numbers that other modules read back (filled by build())

# ----------------------------------------------------------------------------------------------
# Registries
# ----------------------------------------------------------------------------------------------
NODES = {}  # name -> dict(parent, kind, origin, axes, mesh, extras, lod, mods, hidden)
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
    node(name + "_Mesh", name, "mesh", origin=origin, axes=axes, mesh=mesh, **kw)
    return name


def child_mesh(name, pivot_name, mesh, **kw):
    n = NODES[pivot_name + "_Mesh"]
    return node(name, pivot_name, "mesh", origin=n["origin"], axes=n["axes"], mesh=mesh, **kw)


def point(name, origin, parent="Aircraft", axes=IDENT, extras=None):
    return node(name, parent, origin=origin, axes=axes, extras=extras)


def hinge_frame(h, t):
    """Frame whose local X is the hinge axis h; t points to the trailing edge.
    Positive rotation about local X moves the trailing edge towards h x t."""
    x = mk.vnorm(h)
    y = mk.vnorm(mk.vsub(mk.vmul(t, -1.0), mk.vmul(x, mk.vdot(mk.vmul(t, -1.0), x))))
    z = mk.vcross(x, y)
    return (x, y, z)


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


def _flip(m, i):
    m.f[i] = tuple(reversed(m.f[i]))
    if m.fuv[i] is not None:
        m.fuv[i] = tuple(reversed(m.fuv[i]))


def outward(m, centre):
    for i in range(len(m.f)):
        c, n = face_info(m, i)
        if mk.vdot(n, mk.vsub(c, centre)) < 0:
            _flip(m, i)
    return m


def outward_axis(m):
    for i in range(len(m.f)):
        c, n = face_info(m, i)
        s = min(max(-c[1], FUS_S0), FUS_S1)
        zc = (fus_zs(s) + fus_zb(s)) / 2
        if n[0] * c[0] + n[2] * (c[2] - zc) < 0:
            _flip(m, i)
    return m


# ----------------------------------------------------------------------------------------------
# Wings: equal span, both with ailerons, dihedral, stagger
# ----------------------------------------------------------------------------------------------
WINGS = {
    "Upper": dict(le_y=-UP_LE_S, le_z=UP_LE_Z, root_x=0.0),
    "Lower": dict(le_y=-LO_LE_S, le_z=LO_LE_Z, root_x=LO_ROOT_X),
}
for _w in WINGS.values():
    _w.update(chord=CHORD, inc=INCIDENCE, half=HALF)


def _corner(ax, x_end, a, b):
    """Quarter ellipse: spanwise semi-axis a ending at x_end, chordwise semi-axis b."""
    if ax <= x_end - a:
        return 0.0
    u = min((ax - (x_end - a)) / a, 1.0)
    return b * (1.0 - math.sqrt(max(1.0 - u * u, 0.0)))


def tip_b():
    """Chordwise semi-axes (LE curve, TE curve): they meet on the aileron hinge line at the tip."""
    return CHORD - AIL_C, AIL_C


def wing_le(w, x):
    return WINGS[w]["le_y"] - _corner(abs(x), HALF, TIP_LE_A, tip_b()[0])


def wing_te(w, x):
    """Trailing edge (aileron included) at span x."""
    W = WINGS[w]
    ax = abs(x)
    te = W["le_y"] - CHORD + _corner(ax, HALF, TIP_TE_A, tip_b()[1])
    if w == "Upper" and ax < UP_CUT_HW:
        te += UP_CUT_D * math.sqrt(1.0 - (ax / UP_CUT_HW) ** 2)
    return te


def ail_hinge_y(w):
    return WINGS[w]["le_y"] - CHORD + AIL_C


def _af(c, upper):
    return interp(min(max(c, 0.0), 1.0), AF_UP if upper else AF_LO)


def wing_pt(w, x, c, upper, dz=0.0):
    """Point of wing w at span x and chord fraction c of the full chord (0 = LE)."""
    W = WINGS[w]
    y = W["le_y"] - c * CHORD
    z = W["le_z"] + abs(x) * math.tan(math.radians(DIHEDRAL)) - c * CHORD * math.tan(math.radians(W["inc"]))
    z += _af(c, upper) * CHORD
    return (x, y, z + dz)


def c_of_y(w, y):
    return (WINGS[w]["le_y"] - y) / CHORD


def wing_surface_z(w, x, y, upper, dz=0.0):
    """Wing surface height. In the tip zone (outboard of the LE curve start) the section is the same
    airfoil scaled to the LOCAL chord between the curved LE and TE, so the leading-edge radius carries
    round the tip bow and the thickness closes with the elliptical chord (to zero at the tip)."""
    if abs(x) <= HALF - TIP_LE_A:
        return wing_pt(w, x, c_of_y(w, y), upper, dz)[2]
    c = c_of_y(w, y)
    base = wing_pt(w, x, c, upper)[2] - _af(c, upper) * CHORD  # chord plane (dihedral, incidence)
    le, te = wing_le(w, x), wing_te(w, x)
    L = le - te
    t = _af((le - y) / L, upper) * L if L > 1e-6 else 0.0
    return base + t + dz


def chord_line_z(w, x, y):
    return (wing_surface_z(w, x, y, True) + wing_surface_z(w, x, y, False)) / 2


N_AF = 24


def _ring_y(w, x, y0, y1):
    cs = [(1 - math.cos(math.pi * k / (N_AF - 1))) / 2 for k in range(N_AF)]
    ys = [lerp(y0, y1, c) for c in cs]
    up = [(x, y, wing_surface_z(w, x, y, True)) for y in ys]
    lo = [(x, y, wing_surface_z(w, x, y, False)) for y in reversed(ys)]
    return up + lo[1:-1]


def surface_paint(w):
    def fn(c, n):
        return "Mat_Olive_Drab" if c[2] >= chord_line_z(w, c[0], c[1]) else "Mat_Linen"
    return fn


def _tip_stations(x_end, x_stop):
    """Stations through the tip zone, spaced by angle on both quarter ellipses (LE and TE curves),
    up to (not including) x_stop, where the surface closes to a point."""
    xs = set()
    for r in (TIP_LE_A, TIP_TE_A):
        for a in (8, 16, 24, 32, 40, 48, 56, 63, 70, 76, 81, 85, 88, 89.5):
            xs.add(round(x_end - r + r * math.sin(math.radians(a)), 5))
    out = []
    for x in sorted(xs):
        if x < x_stop - 1e-4 and (not out or x - out[-1] > 0.004):
            out.append(x)
    return out


def _x_where(a, b, d):
    """Span where a quarter ellipse (spanwise a, chordwise b, ending at HALF) is d short of its end."""
    return HALF - a + a * math.sqrt(max(1.0 - (d / b) ** 2, 0.0))


def _loft_to_point(rings, tip):
    """Loft closed rings, cap the root, and close the far end on a single vertex (a smooth tip with
    one shared normal, no end plate)."""
    m = mk.loft(rings, None, cap_start=True)
    n = len(rings[0])
    base = (len(rings) - 1) * n
    m.v.append(tip)
    t = len(m.v) - 1
    for j in range(n):
        m.face((base + j, base + (j + 1) % n, t))
    return m


def build_wings():
    g = HINGE_GAP
    rect = MUST["uv"]["chequer_wing"]
    for w in ("Upper", "Lower"):
        W = WINGS[w]
        x0 = W["root_x"]
        if w == "Upper":
            xs = [0.0, 0.10, 0.20, 0.30, 0.40, 0.48, UP_CUT_HW] + stations(UP_CUT_HW, AIL_X0 - g, 0.30)[1:]
        else:
            xs = stations(x0, AIL_X0 - g, 0.30)
        rings = [_ring_y(w, x, wing_le(w, x), wing_te(w, x)) for x in xs]
        hy = ail_hinge_y(w)
        # fixed part: the LE bow closes onto the hinge line (+ gap) in a single point
        xf = _x_where(LE_CORNER_R, tip_b()[0], g)
        ax = stations(AIL_X0 + g, HALF - LE_CORNER_R, 0.30) + _tip_stations(HALF, xf)
        for x in ax:
            rings.append(_ring_y(w, x, wing_le(w, x), hy + g))
        tip = (xf, hy + g, wing_surface_z(w, xf, hy + g, True))
        m = paint(_loft_to_point(rings, tip), surface_paint(w))
        m.smooth_angle = 50.0
        static(f"Wing_{w}_R", "Exterior", m)
        static(f"Wing_{w}_L", "Exterior", m.mirrored_x())

        # aileron: hinge line straight, outer end follows the rounded tip and closes in a point
        xa = _x_where(TE_CORNER_R, tip_b()[1], g)
        ail_x = stations(AIL_X0 + g, HALF - TE_CORNER_R, 0.30)
        ail_x += [x for x in _tip_stations(HALF, xa) if x > ail_x[-1] + 0.004]
        arings = [_ring_y(w, x, hy - g, wing_te(w, x)) for x in ail_x]
        atip = (xa, hy - g, wing_surface_z(w, xa, hy - g, True))
        ail = paint(_loft_to_point(arings, atip), surface_paint(w))
        ail.smooth_angle = 50.0
        xe = xa

        def hp(x):
            return (x, hy, chord_line_z(w, x, hy))

        h0, h1 = hp(AIL_X0), hp(xe)
        d = mk.vsub(h1, h0)
        for side, sx in (("R", 1.0), ("L", -1.0)):
            a = (sx * h0[0], h0[1], h0[2])
            b = (sx * h1[0], h1[1], h1[2])
            hx = (d[0], sx * d[1], sx * d[2])
            pivot(f"Aileron_{w}_{side}", "Exterior", a, ail if sx > 0 else ail.mirrored_x(),
                  hinge_axes=hinge_frame(hx, (0.0, -1.0, 0.0)))
            CONTROLS.append(dict(node=f"Aileron_{w}_{side}", kind="aileron", surface=f"Wing_{w}_{side}",
                                 positive="trailing_edge_down", min_deg=-20.0, max_deg=20.0,
                                 hinge=(a, b), command_sign=1.0 if sx > 0 else -1.0))
        # control horns top and bottom near the inboard end
        xh = AIL_X0 + 0.35
        zt = wing_surface_z(w, xh, hy - 0.04, True)
        zb = wing_surface_z(w, xh, hy - 0.04, False)
        horn = merge([
            mk.plate([(0, 0), (0.05, 0), (0.012, 0.09), (-0.004, 0.09)], 0.004, "Mat_Steel",
                     origin=(xh, hy - 0.01, zt - 0.004), u=(0, -1, 0), v=(0, 0, 1)),
            mk.plate([(0, 0), (0.05, 0), (0.012, -0.09), (-0.004, -0.09)], 0.004, "Mat_Steel",
                     origin=(xh, hy - 0.01, zb + 0.004), u=(0, -1, 0), v=(0, 0, 1)),
        ])
        child_mesh(f"Aileron_{w}_R_Horn", f"Aileron_{w}_R", horn)
        child_mesh(f"Aileron_{w}_L_Horn", f"Aileron_{w}_L", horn.mirrored_x())

    # aileron cables: upper and lower ailerons joined by a cable at the horns [assumed, standard]
    xh = AIL_X0 + 0.35
    cab = merge([mk.tube((xh, ail_hinge_y("Lower") - 0.03, wing_surface_z("Lower", xh, ail_hinge_y("Lower") - 0.03, True) + 0.09),
                         (xh, ail_hinge_y("Upper") - 0.03, wing_surface_z("Upper", xh, ail_hinge_y("Upper") - 0.03, False) - 0.09),
                         0.0018, 5, "Mat_Steel")])
    static("Cables_Aileron_R", "Exterior", cab)
    static("Cables_Aileron_L", "Exterior", cab.mirrored_x())

    # lower centre section under the fuselage: a covered, flat wing panel joining the two roots, carried
    # on short struts below the fuselage (the fuselage sits in the gap, clear of the lower wing).
    # [plan front view: the lower wing runs on unbroken under the fuselage; web: BAE Systems heritage
    #  "fully covered lower wing centre section", Wikipedia / historynet: fuselage on struts in the gap.
    #  Paint not visible: assumed as the wing panels, olive top, linen underside]
    def flat_ring(x):
        return [(x, y, z) for _, y, z in _ring_y("Lower", LO_ROOT_X, wing_le("Lower", LO_ROOT_X),
                                                 wing_te("Lower", LO_ROOT_X))]
    csm = paint(mk.loft([flat_ring(-LO_ROOT_X - 0.002), flat_ring(0.0), flat_ring(LO_ROOT_X + 0.002)], None,
                        cap_start=True, cap_end=True), surface_paint("Lower"))
    csm.smooth_angle = 50.0
    cs = [csm]
    for c in SPAR_C:
        y = WINGS["Lower"]["le_y"] - c * CHORD
        z = wing_pt("Lower", LO_ROOT_X, c, True)[2] - 0.035
        for sx in (-1.0, 1.0):
            x = sx * 0.28
            cs.append(mk.strut((x, y, z + 0.03), (x, y, fus_zb(-y) + 0.01), 0.05, 0.02, 10, "Mat_Wood_Strut"))
    static("Lower_Centre_Section", "Exterior", merge(cs))

    # chequerboards near the tips, almost the full chord, outer edge where the tip curve begins:
    # under the lower wings [booklet cut-out sheet ccdaf57f: on the linen halves of both panels; the
    # museum photo shows the upper wing's underside plain] and on top of the upper wings [Rozwadowski top
    # view: chequerboard drawn on the upper surface by the tip; size as on the booklet sheet]
    def decal(w, x0, x1, y0, y1, uv_rect, top, ya, yb, n=10):
        """Sheet over [x0, x1] x [ya, yb]; UVs map the whole rectangle [x0, x1] x [y0, y1]."""
        def fn(s, t):
            x, y = lerp(x0, x1, t), lerp(ya, yb, s)
            return (x, y, wing_surface_z(w, x, y, top, 0.003 if top else -0.003))

        def uv(s, t):
            p = fn(s, t)
            return (lerp(uv_rect[0], uv_rect[2], (p[0] - x0) / (x1 - x0)),
                    lerp(uv_rect[1], uv_rect[3], (p[1] - y0) / (y1 - y0)))

        return mk.sheet(fn, n, n, "Mat_Markings", uv)

    # split at the hinge gap: the aft part rides on the aileron
    cq = CHORD - 0.08  # square side
    cx1 = HALF - TIP_LE_A
    cx0 = max(cx1 - cq, AIL_X0 + HINGE_GAP + 0.005)
    for w, top in (("Lower", False), ("Upper", True)):
        yl = WINGS[w]["le_y"]
        hy = ail_hinge_y(w)
        y0, y1 = yl - 0.04, yl - 0.04 - cq
        # orientation from the cut-out sheet: upper surface (panel 51aP) red at outboard-forward and
        # inboard-aft; underside (panel 49aP) red at inboard-forward and outboard-aft; port mirrored
        base = rect if top else (rect[0], rect[3], rect[2], rect[1])
        for side, sx in (("R", 1.0), ("L", -1.0)):
            rr = base if sx > 0 else (base[2], base[1], base[0], base[3])
            d = decal(w, cx0, cx1, y0, y1, rr, top, y0, hy + HINGE_GAP + 0.004)
            a_ = decal(w, cx0, cx1, y0, y1, rr, top, hy - HINGE_GAP - 0.004, y1, 4)
            static(f"Wing_{w}_{side}_Markings", "Exterior", d if sx > 0 else d.mirrored_x(), keep_normals=True)
            child_mesh(f"Aileron_{w}_{side}_Markings", f"Aileron_{w}_{side}", a_ if sx > 0 else a_.mirrored_x(),
                       keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Fuselage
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


def fus_e(s):
    return interp(s, FUS_E)


NB, NSD, NT = 11, 6, 21


def top_z(s, x, hw, zt, zs):
    """Top arch: superellipse of exponent fus_e(s) (2 = ellipse at the nose, flatter aft)."""
    u = min(abs(x) / hw, 1.0)
    e = fus_e(s)
    return zs + (zt - zs) * max(1.0 - u ** e, 0.0) ** (1.0 / e)


def fus_section(s):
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


def fus_x_at(s, z):
    """Half width of the skin at station s and height z."""
    hw, zt, zs, zb, bc = fus_hw(s), fus_zt(s), fus_zs(s), fus_zb(s), fus_bc(s)
    if z > zs:
        if z >= zt:
            return 0.0
        lo, hi = 0.0, hw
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
    hw, zt, zs, zb, bc = fus_hw(s), fus_zt(s), fus_zs(s), fus_zb(s), fus_bc(s)
    u = min(abs(x) / hw, 1.0)
    if top:
        return top_z(s, x, hw, zt, zs)
    return zb + bc * u * u


def skin_ray(s, ang_deg, r0=0.05):
    """Distance from the thrust axis to the skin along a ray in the section plane at angle
    ang_deg from vertical (positive to starboard)."""
    a = math.radians(ang_deg)
    lo, hi = r0, 1.5
    for _ in range(50):
        mid = (lo + hi) / 2
        x, z = mid * math.sin(a), mid * math.cos(a)
        inside = abs(x) <= fus_x_at(s, z) and fus_z_at(s, x, False) <= z <= fus_z_at(s, x, True)
        if inside:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _panel(parts, s_list):
    rings = []
    for s in s_list:
        sec = fus_section(s)
        ring = []
        for k, part in enumerate(parts):
            pts = sec[part]
            ring += pts if k == len(parts) - 1 else pts[:-1]
        rings.append(ring)
    return outward_axis(mk.loft(rings, None, closed=False))


def superellipse(s0, s1, hw, n=40, e=3.0):
    cy, hl = -(s0 + s1) / 2, (s1 - s0) / 2
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        ca, sa = math.cos(a), math.sin(a)
        out.append((hw * math.copysign(abs(ca) ** (2 / e), ca), cy + hl * math.copysign(abs(sa) ** (2 / e), sa)))
    return out


def prism(outline_xy, z0, z1):
    return mk.loft([[(x, y, z0) for x, y in outline_xy], [(x, y, z1) for x, y in outline_xy]], None,
                   cap_start=True, cap_end=True)


def side_cutter(pts_sz, s_mid, z_mid, side=1.0, depth=0.05):
    """Prism through the side skin from an outline [(s, z)]."""
    x0 = fus_x_at(s_mid, z_mid)
    return mk.loft([[(side * (x0 - depth), -s, z) for s, z in pts_sz],
                    [(side * (x0 + depth), -s, z) for s, z in pts_sz]], None, cap_start=True, cap_end=True)


def slot_outline(s, z, length, height, n=6):
    """Horizontal louvre slot with round ends: (s, z) centre, length along s."""
    r = height / 2
    pts = []
    for k in range(n + 1):
        a = -math.pi / 2 + math.pi * k / n
        pts.append((s - length / 2 + r - r * math.cos(a), z + r * math.sin(a)))
    for k in range(n + 1):
        a = math.pi / 2 + math.pi * k / n
        pts.append((s + length / 2 - r - r * math.cos(a), z + r * math.sin(a)))
    return pts


# no louvres on the side panels: the columns of horizontal slots on photo eedaeb0d are the radiator
# shutters in the flat front face, seen obliquely (booklet 620b83bf, cover 86e97c93, print parts on c9050218)
# round openings in the side cowl [photo nose view: function not identified]: (s, z, r)
COWL_HOLES = [(0.58, -0.17, 0.034), (0.66, -0.15, 0.018), (0.44, -0.31, 0.026), (0.86, -0.33, 0.018)]
COWL_HOLE_TOP = (0.26, 0.47, 0.011)  # small hole near the top of the nose ring [photo]


def bank_dir(side):
    a = math.radians(BANK_ANGLE) * side
    return (math.sin(a), 0.0, math.cos(a))


def bank_extent(side):
    s0, s1 = BANK_S
    if side < 0:
        s0, s1 = s0 + BANK_DS, s1 + BANK_DS
    return s0, s1


def bank_r_out(side):
    """Outer face of the cam box: 25 mm proud of the cowl skin along the bank axis [photo]."""
    s0, s1 = bank_extent(side)
    return max(skin_ray(s, side * BANK_ANGLE) for s in (s0, (s0 + s1) / 2, s1)) + 0.025


def build_fuselage():
    # ---- fabric-covered box girder aft of the firewall ----------------------------------------
    st = [COWL_S1, 1.40, 1.60, 1.80, 1.98, 2.16, 2.30, 2.45, 2.62, 2.70, 2.80, 3.00, 3.20, 3.38,
          3.70, 4.00, 4.30, 4.60, 4.90, 5.20, 5.43, 5.70, 6.00, 6.30, 6.60, FUS_S1]
    m = mk.loft([fus_ring(s) for s in st], None, cap_start=True, cap_end=True)
    outward_axis(m)

    def mat(c, n):
        if n[2] < -0.6:
            return "Mat_Linen"
        if -c[1] < 2.70 and n[2] > 0.35:
            return "Mat_Cowl_Grey"  # metal top decking round the pilot [booklet 8b36fcfc]
        return "Mat_Olive_Drab"

    paint(m, mat)
    m.smooth_angle = 25.0
    cuts = [("cut", prism(superellipse(*PILOT_OPEN, 64, 2.6), 0.30, 1.0)),
            ("cut", prism(superellipse(*OBS_OPEN, 64, 2.2), 0.30, 1.0))]
    static("Fuselage", "Exterior", m, mods=[("solidify", 0.004, "Mat_Fabric_Inner")] + cuts)
    MUST["pilot_outline"] = superellipse(*PILOT_OPEN, 64, 2.6)
    MUST["obs_outline"] = superellipse(*OBS_OPEN, 64, 2.2)

    # ---- nose: shell ring, side panels with louvres, top panel, belly ------------------------
    front_s = [FUS_S0, 0.18, 0.20, 0.23, 0.26, NOSE_S1]
    cowl_s = [NOSE_S1, 0.36, 0.42, 0.48, 0.55, 0.62, 0.70, 0.78, 0.86, 0.95, 1.04, 1.14, COWL_S1]
    solid = ("solidify", 0.003, "Mat_Metal_Inner")
    grey = lambda c, n: "Mat_Cowl_Grey"  # noqa: E731
    nose = paint(_panel(["side_R", "top", "side_L"], front_s), grey)
    nose.smooth_angle = 60.0
    hs, hz, hr = COWL_HOLE_TOP
    hx = fus_x_at(hs, hz)
    static("Cowl_Nose", "Exterior", nose, mods=[solid, ("cut", mk.tube((hx - 0.04, -hs, hz), (hx + 0.04, -hs, hz), hr, 10))])
    belly = paint(_panel(["belly"], front_s + cowl_s[1:]), grey)
    belly.smooth_angle = 60.0
    static("Cowl_Belly", "Exterior", belly, mods=[solid])

    # bank openings: a slot in the shoulder along each cylinder bank [photo: the black cam boxes
    # stand out of the cowl at the shoulders]
    def bank_cut(side):
        s0, s1 = bank_extent(side)
        d = bank_dir(side)
        r = bank_r_out(side) - 0.06
        pp = mk.vnorm((side * math.cos(math.radians(BANK_ANGLE)), 0.0, -math.sin(math.radians(BANK_ANGLE))))
        c = (d[0] * r + pp[0] * 0.04, 0.0, d[2] * r + pp[2] * 0.04)
        # width across the bank: -0.07 .. +0.15 m (outward-down side), room for the exhaust stubs
        return mk.obox((c[0], -s0 + 0.01, c[2]), (c[0], -s1 - 0.01, c[2]), 0.22, 0.20, None, up=d)

    top = paint(_panel(["top"], cowl_s), grey)
    top.smooth_angle = 40.0
    # Vickers trough along the centreline ahead of the muzzle [web, Rozwadowski legend 1;
    # on the Hispano nose not visible: assumed on the centreline]
    trough = prism([(-0.035, -FUS_S0 + 0.05), (0.035, -FUS_S0 + 0.05), (0.035, -GUN_S[0] - 0.02),
                    (-0.035, -GUN_S[0] - 0.02)], GUN_Z - 0.02, 1.0)
    static("Cowl_Top", "Exterior", top, mods=[solid, ("cut", trough), ("cut", bank_cut(1.0)), ("cut", bank_cut(-1.0))])
    nose_trough = prism([(-0.035, 0.0), (0.035, 0.0), (0.035, -NOSE_S1 - 0.02), (-0.035, -NOSE_S1 - 0.02)],
                        GUN_Z - 0.02, 1.0)
    NODES["Cowl_Nose"]["mods"].append(("cut", nose_trough))

    side = paint(_panel(["side_R"], cowl_s), grey)
    side.smooth_angle = 40.0
    cutsR = []
    for s, z, r in COWL_HOLES:
        x = fus_x_at(s, z)
        cutsR.append(("cut", mk.tube((x - 0.05, -s, z), (x + 0.05, -s, z), r, 16)))
    cutsR.append(("cut", bank_cut(1.0)))
    static("Cowl_Side_R", "Exterior", side, mods=[solid] + cutsR)
    cutsL = [(k, c.mirrored_x()) for k, c in cutsR[:-1]] + [("cut", bank_cut(-1.0))]
    static("Cowl_Side_L", "Exterior", side.mirrored_x(), mods=[solid] + cutsL)

    # hole rims, panel seams and fasteners
    det = []
    for s, z, r in COWL_HOLES:
        x = fus_x_at(s, z)
        det.append(mk.torus((x + 0.002, -s, z), (1, 0, 0), r + 0.004, 0.003, 16, 4, "Mat_Cowl_Grey"))
    seams = []
    for s in (NOSE_S1, COWL_S1):
        pts = [(x + 0.0015 * (1 if x >= 0 else -1), y, z) for x, y, z in fus_section(s)["side_R"]]
        seams.append(mk.polytube(pts, 0.0025, 4, "Mat_Steel_Dark"))
    zl = fus_zs(0.8) + 0.01
    seams.append(mk.polytube([(fus_x_at(s, zl) + 0.0015, -s, zl) for s in stations(NOSE_S1, COWL_S1, 0.08)],
                             0.0025, 4, "Mat_Steel_Dark"))
    for s in stations(NOSE_S1 + 0.04, COWL_S1 - 0.04, 0.10):
        for z in (zl - 0.02, fus_zb(s) + fus_bc(s) + 0.03):
            x = fus_x_at(s, z)
            seams.append(mk.tube((x, -s, z), (x + 0.004, -s, z), 0.006, 8, "Mat_Steel"))
    d = merge(det + seams)
    static("Cowl_Details_R", "Exterior", d)
    static("Cowl_Details_L", "Exterior", d.mirrored_x())

    # ---- frontal radiator: flat face, frame, shutter columns, centre strip with the shaft opening ----
    # Layout from the museum photo eedaeb0d (front face of the real aircraft) and cover 86e97c93:
    #  - rounded-rectangle frame; a left, a centre and a right column of horizontal slats;
    #  - side columns run from just under the top edge to just below the shaft opening [photo];
    #  - the centre strip carries a round filler hole at the top, slats below it down to the shaft
    #    opening [cover, photo]; below the opening and below the side columns the face is plain [photo];
    #  - two round holes low on the face either side of the hub [photo: function not identified].
    # Booklet drawing 620b83bf draws the round opening higher; the photo of the real aircraft and the
    # painting both put it on the shaft, so the photo wins. Slat pitch derive (drawing: 17 per column).
    # Static: no source shows the slats move.
    sec = fus_section(FUS_S0)
    outline = [(x, z) for x, _, z in sec["belly"][:-1] + sec["side_R"][:-1] + sec["top"][:-1] + sec["side_L"][:-1]]
    zc_f = (fus_zt(FUS_S0) + fus_zb(FUS_S0)) / 2
    hw_f = fus_hw(FUS_S0)
    kx, kz = (hw_f - 0.055) / hw_f, (fus_zt(FUS_S0) - zc_f - 0.055) / (fus_zt(FUS_S0) - zc_f)
    inner = [(x * kx, zc_f + (z - zc_f) * kz) for x, z in outline]
    ring = mk.plate(outline, 0.020, "Mat_Cowl_Grey", origin=(0, -FUS_S0 + 0.010, 0), u=(1, 0, 0), v=(0, 0, 1))
    core_cut = mk.loft([[(x, -FUS_S0 + 0.05, z) for x, z in inner], [(x, -FUS_S0 - 0.05, z) for x, z in inner]],
                       None, cap_start=True, cap_end=True)
    static("Radiator_Shell", "Exterior", ring, mods=[("cut", core_cut)])
    MUST["rad_inner"] = inner
    xs_ = [x for x, _ in inner]
    zs_i = [z for _, z in inner]
    xmin, xmax, zmin, zmax = min(xs_), max(xs_), min(zs_i), max(zs_i)
    POST_X, POST_W = 0.115, 0.045  # centre-strip posts [derive: photo/drawing, strip ~ 1/3 of the width]
    HUB_R = 0.12  # round opening round the shaft (shaft on z = 0) [derive: photo]
    Z_TOP = zmax - 0.06  # top of the slat columns [photo: thin plain band under the frame]
    Z_SIDE_LOW = -HUB_R - 0.06  # side columns end just below the shaft opening [photo]
    Z_FILL = zmax - 0.13  # filler hole centre, top of the centre strip [cover]
    Z_CTR_TOP = zmax - 0.21  # centre-strip slats start under the filler hole [cover]
    yf = -FUS_S0 + 0.006
    g = []

    def clip(poly, z0, z1):
        """Part of the polygon [(x, z)] with z0 <= z <= z1 (two half-plane clips)."""
        def half(pts, keep, zc):
            out = []
            for k in range(len(pts)):
                p0, p1 = pts[k], pts[(k + 1) % len(pts)]
                i0, i1 = keep(p0[1]), keep(p1[1])
                if i0:
                    out.append(p0)
                if i0 != i1:
                    t = (zc - p0[1]) / (p1[1] - p0[1])
                    out.append((lerp(p0[0], p1[0], t), zc))
            return out
        return half(half(poly, lambda z: z >= z0, z0), lambda z: z <= z1, z1)

    def face_plate(pts):
        g.append(mk.plate(pts, 0.010, "Mat_Cowl_Grey", origin=(0, yf + 0.004, 0), u=(1, 0, 0), v=(0, 0, 1)))

    n_sl = 17
    pitch = (zmax - zmin) / n_sl
    for k in range(n_sl):
        z = zmin + pitch * (k + 0.5)
        cr = [v for _, v in _poly_cross([(zz, xx) for xx, zz in inner], z)]  # x extent of the opening at z
        if len(cr) < 2:
            continue
        x0, x1 = min(cr), max(cr)
        if Z_SIDE_LOW < z < Z_TOP:  # side columns
            for a_, b_ in ((x0, -POST_X - POST_W / 2), (POST_X + POST_W / 2, x1)):
                if b_ - a_ > 0.01:
                    g.append(mk.obox((a_, yf, z), (b_, yf, z), 0.035, 0.010, "Mat_Cowl_Grey", up=(0, -0.5, 0.87)))
        if HUB_R + 0.03 < z < Z_CTR_TOP:  # centre strip: between the filler hole and the shaft opening
            g.append(mk.obox((-POST_X, yf, z), (POST_X, yf, z), 0.035, 0.010, "Mat_Cowl_Grey", up=(0, -0.5, 0.87)))
    for sx in (-1.0, 1.0):  # the two posts of the centre strip
        g.append(mk.box((sx * POST_X, yf, (zmin + zmax) / 2), (POST_W, 0.040, zmax - zmin), "Mat_Cowl_Grey"))
    # plain parts of the face [photo]: band under the frame, lower face, centre strip round the hub
    face_plate(clip(inner, Z_TOP, zmax + 0.01))
    face_plate(clip(inner, zmin - 0.01, Z_SIDE_LOW))
    face_plate([(-POST_X, Z_CTR_TOP), (POST_X, Z_CTR_TOP), (POST_X, Z_TOP), (-POST_X, Z_TOP)])
    face_plate([(-POST_X, Z_SIDE_LOW), (POST_X, Z_SIDE_LOW), (POST_X, HUB_R + 0.03), (-POST_X, HUB_R + 0.03)])
    g.append(mk.torus((0.0, yf + 0.012, 0.0), (0, 1, 0), HUB_R, 0.014, 32, 6, "Mat_Cowl_Grey"))
    g.append(mk.disc((0.0, yf + 0.010, Z_FILL), (0, 1, 0), 0.045, 20, "Mat_Black"))
    g.append(mk.torus((0.0, yf + 0.011, Z_FILL), (0, 1, 0), 0.047, 0.008, 20, 4, "Mat_Steel"))
    for sx in (-1.0, 1.0):  # two round holes low on the face [photo: function not identified]
        hp = (sx * 0.55 * xmax, yf + 0.010, Z_SIDE_LOW - 0.10)
        g.append(mk.disc(hp, (0, 1, 0), 0.028, 16, "Mat_Black"))
        g.append(mk.torus((hp[0], hp[1] + 0.001, hp[2]), (0, 1, 0), 0.030, 0.006, 16, 4, "Mat_Cowl_Grey"))
    hub_cut = mk.tube((0.0, yf + 0.05, 0.0), (0.0, yf - 0.05, 0.0), HUB_R - 0.02, 32)
    static("Radiator_Grille", "Exterior", merge(g), mods=[("cut", hub_cut)])
    # drain boss under the front [photo: round boss right of the hub, low]
    static("Radiator_Drain", "Exterior", mk.tube((0.16, -FUS_S0 + 0.01, -0.17), (0.16, -FUS_S0 - 0.02, -0.17),
                                                 0.022, 12, "Mat_Steel"))

    # ---- step (legend 5/23) on the port side by the lower wing root [plan] ------------------------
    x = -(fus_x_at(2.30, -0.30) + 0.002)
    static("Step", "Exterior", merge([
        mk.box((x - 0.002, -2.30, -0.30), (0.006, 0.16, 0.10), "Mat_Steel_Dark"),
        mk.box((x - 0.03, -2.30, -0.345), (0.06, 0.14, 0.008), "Mat_Steel_Dark")]))

    # ---- markings ----------------------------------------------------------------------------
    uv = MUST["uv"]

    def side_decal(s0, s1, z0, z1, rect, sx, nu=10, nv=6, trim=0.0):
        """`trim`: part of the empty margin left out on each side, so that a filtered view does not
        draw the neighbouring paint of the texture along the edge."""
        def fn(i, j):
            i, j = lerp(trim, 1.0 - trim, i), lerp(trim, 1.0 - trim, j)
            t = i if sx < 0 else 1.0 - i
            s = lerp(s0, s1, t)
            z = lerp(z0, z1, j)
            return (sx * (fus_x_at(s, z) + 0.004), -s, z)

        def uvf(i, j):
            i, j = lerp(trim, 1.0 - trim, i), lerp(trim, 1.0 - trim, j)
            return (lerp(rect[0], rect[2], i), lerp(rect[1], rect[3], j))

        return mk.sheet(fn, nu, nv, "Mat_Markings", uvf)

    port, stbd = [], []
    for sx, out in ((-1.0, port), (1.0, stbd)):
        out.append(side_decal(3.70, 4.22, -0.21, 0.31, uv["chequer"], sx, 8, 8))  # [booklet 724105fa]
        out.append(side_decal(4.28, 4.58, 0.20, 0.27, uv["serial_small"], sx, 4, 2, 0.05))  # "20.48" yellow
        out.append(side_decal(4.70, 5.75, -0.16, 0.10, uv["serial"], sx, 12, 4, 0.04))  # "H.1279" white
        out.append(side_decal(6.00, 6.36, -0.13, 0.12, uv["eight"], sx, 4, 4))  # white "8" on red
    static("Fuselage_Markings_Port", "Exterior", merge(port), keep_normals=True)
    static("Fuselage_Markings_Starboard", "Exterior", merge(stbd), keep_normals=True)


def _poly_cross(poly, x):
    """Intersections (x, z) of the vertical line at x with a closed polygon [(x, z)]."""
    out = []
    n = len(poly)
    for k in range(n):
        (x0, z0), (x1, z1) = poly[k], poly[(k + 1) % n]
        if (x0 - x) * (x1 - x) <= 0 and x0 != x1:
            t = (x - x0) / (x1 - x0)
            out.append((x, lerp(z0, z1, t)))
    return out


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def build_tail():
    g = HINGE_GAP

    def lz(c, n):
        # by position, not by face normal (lens_plate winding is not outward): olive top, linen underside
        return "Mat_Olive_Drab" if c[2] >= STAB_Z else "Mat_Linen"

    hy = -ELEV_HINGE_S
    le = -STAB_ROOT_LE_S
    a = STAB_HALF - STAB_TIP_X0  # tip semi-axis spanwise
    # stabiliser: root at the fuselage centre (it passes through), tip = front half of an ellipse
    stab = [(0.0, le), (STAB_TIP_X0, le)]
    for k in range(1, 13):
        t = k / 12 * math.pi / 2
        stab.append((STAB_TIP_X0 + a * math.sin(t), hy + (le - hy) * math.cos(t)))
    stab[-1] = (STAB_HALF, hy + g)
    stab += [(0.0, hy + g)]
    st = mk.lens_plate(stab, STAB_T, None, origin=(0, 0, STAB_Z), inset=0.025, flat=lambda u, v: abs(u) < 1e-9)
    paint(st, lz)
    st.smooth_angle = 50.0
    static("Stab_H_R", "Exterior", st)
    static("Stab_H_L", "Exterior", st.mirrored_x())

    te = hy - ELEV_CHORD
    el = [(0.13, hy - g), (STAB_HALF, hy - g)]
    for k in range(1, 13):
        t = k / 12 * math.pi / 2
        el.append((STAB_TIP_X0 + a * math.cos(t), hy - g + (te - hy + g) * math.sin(t)))
    el += [(0.30, te), (0.13, te + 0.20)]  # notch for the rudder [plan top view]
    em = mk.lens_plate(el, STAB_T * 0.85, None, origin=(0, 0, STAB_Z), inset=0.025)
    paint(em, lz)
    em.smooth_angle = 50.0
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a0 = (sx * 0.13, hy, STAB_Z)
        b0 = (sx * STAB_HALF, hy, STAB_Z)
        pivot(f"Elevator_{side}", "Exterior", a0, em if sx > 0 else em.mirrored_x(),
              hinge_axes=hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        CONTROLS.append(dict(node=f"Elevator_{side}", kind="elevator", surface=f"Stab_H_{side}",
                             positive="trailing_edge_down", min_deg=-25.0, max_deg=25.0,
                             hinge=(a0, b0), command_sign=1.0))

    # fin and rudder from the traced side-view outline
    ry = -RUD_HINGE_S
    fin = [(S(x), Z(y)) for x, y in FIN_TRACE]
    fin[-1] = (RUD_HINGE_S - g, fin[-1][1])
    fin_pts = fin + [(RUD_HINGE_S - g, fus_zt(FUS_S1 - 0.02) - 0.01)]
    fm = mk.lens_plate([(-s, z) for s, z in fin_pts], 0.035, "Mat_Olive_Drab", origin=(0, 0, 0), u=(0, 1, 0),
                       v=(0, 0, 1), inset=0.015)
    static("Stab_V", "Exterior", fm)
    rud = [(S(x), Z(y)) for x, y in RUD_TRACE]
    rud[0] = (RUD_HINGE_S + g, rud[0][1])
    rud[-1] = (RUD_HINGE_S + g, rud[-1][1])
    # smooth through the trace (Catmull-Rom)
    ext = [rud[0]] + rud + [rud[-1]]
    curve = []
    for k in range(len(rud) - 1):
        p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
        for j in range(4):
            t = j / 4
            curve.append(tuple(0.5 * (2 * p1[i] + (-p0[i] + p2[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t * t
                                      + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t ** 3) for i in range(2)))
    curve.append(rud[-1])
    MUST["rudder_outline"] = curve
    rm = mk.lens_plate([(-s, z) for s, z in curve], 0.035, "Mat_Olive_Drab", origin=(0, 0, 0), u=(0, 1, 0),
                       v=(0, 0, 1), inset=0.02)
    z_hi, z_lo = rud[0][1], rud[-1][1]
    pivot("Rudder", "Exterior", (0.0, ry, (z_lo + z_hi) / 2), rm,
          hinge_axes=hinge_frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)))
    CONTROLS.append(dict(node="Rudder", kind="rudder", surface="Stab_V", positive="trailing_edge_left",
                         min_deg=-30.0, max_deg=30.0, hinge=((0.0, ry, z_hi), (0.0, ry, z_lo)), command_sign=1.0))
    rect = MUST["uv"]["chequer"]
    dec = []
    for sx in (-1.0, 1.0):
        s0, s1, z0, z1 = 7.12, 7.42, 0.33, 0.63  # [booklet c9050218 parts 41/42]

        def fn(i, j, sx=sx):
            t = i if sx < 0 else 1.0 - i
            return (sx * 0.019, -lerp(s0, s1, t), lerp(z0, z1, j))

        dec.append(mk.sheet(fn, 2, 2, "Mat_Markings",
                            lambda i, j: (lerp(rect[0], rect[2], i), lerp(rect[1], rect[3], j))))
    child_mesh("Rudder_Markings", "Rudder", merge(dec), keep_normals=True)

    # control horns and cables (legend 10, 12)
    eh = merge([
        mk.plate([(0, 0), (0.05, 0), (0.03, 0.10), (0.015, 0.10)], 0.004, "Mat_Steel",
                 origin=(0.30, hy - 0.01, STAB_Z + 0.014), u=(0, -1, 0), v=(0, 0, 1)),
        mk.plate([(0, 0), (0.05, 0), (0.03, -0.10), (0.015, -0.10)], 0.004, "Mat_Steel",
                 origin=(0.30, hy - 0.01, STAB_Z - 0.014), u=(0, -1, 0), v=(0, 0, 1)),
    ])
    child_mesh("Elevator_R_Horn", "Elevator_R", eh)
    child_mesh("Elevator_L_Horn", "Elevator_L", eh.mirrored_x())
    rh = merge([mk.plate([(0, -0.02), (0.11, -0.008), (0.11, 0.008), (0, 0.02)], 0.004, "Mat_Steel",
                         origin=(sx * 0.017, ry - 0.03, -0.25), u=(sx, 0, 0), v=(0, 0, 1)) for sx in (-1.0, 1.0)])
    child_mesh("Rudder_Horn", "Rudder", rh)
    cables = []
    for sx in (-1.0, 1.0):
        cables.append(mk.tube((sx * 0.31, hy - 0.03, STAB_Z + 0.11), (sx * fus_x_at(6.2, 0.05), -6.2, 0.05), 0.0018, 5, "Mat_Steel"))
        cables.append(mk.tube((sx * 0.31, hy - 0.03, STAB_Z - 0.11), (sx * fus_x_at(6.2, -0.08), -6.2, -0.08), 0.0018, 5, "Mat_Steel"))
        cables.append(mk.tube((sx * 0.127, ry - 0.03, -0.25), (sx * fus_x_at(6.5, -0.12), -6.5, -0.12), 0.0018, 5, "Mat_Steel"))
    static("Tail_Control_Cables", "Exterior", merge(cables))
    # tailplane bracing wires to the fin and the bottom of the fuselage [plan side view]
    tw = []
    for sx in (-1.0, 1.0):
        tw.append(wire((sx * 0.015, -6.80, 0.55), (sx * 1.05, -6.75, STAB_Z + 0.02), False))
        tw.append(wire((sx * 0.05, -6.80, -0.12), (sx * 1.05, -6.75, STAB_Z - 0.02), False))
    static("Wires_Tail", "Exterior", merge(tw))


# ----------------------------------------------------------------------------------------------
# Struts, cabane, bracing wires
# ----------------------------------------------------------------------------------------------
def wire(p0, p1, turnbuckle=True):
    parts = [mk.tube(p0, p1, 0.0018, 4, "Mat_Steel", caps=False)]
    if turnbuckle:
        d = mk.vnorm(mk.vsub(p1, p0))
        parts.append(mk.tube(mk.vadd(p0, mk.vmul(d, 0.06)), mk.vadd(p0, mk.vmul(d, 0.14)), 0.005, 6, "Mat_Steel"))
    return merge(parts)


def under_upper(x, c, dz=-0.003):
    return wing_pt("Upper", x, c, False, dz)


def over_lower(x, c, dz=0.003):
    return wing_pt("Lower", x, c, True, dz)


CABANE_X = 0.40  # cabane feet on the top longerons [plan front view]


def build_struts():
    # interplane struts: front and rear spar, two bays, varnished spruce [photo]
    parts, wires_ = [], []
    for x in STRUT_X:
        for c in SPAR_C:
            lo_, up_ = over_lower(x, c), under_upper(x, c)
            parts.append(mk.strut(lo_, up_, 0.085, 0.034, 12, "Mat_Wood_Strut"))
            for p in (lo_, up_):
                parts.append(mk.box(p, (0.05, 0.07, 0.014), "Mat_Steel_Dark"))
    static("Struts_Interplane_R", "Exterior", merge(parts))
    static("Struts_Interplane_L", "Exterior", merge(parts).mirrored_x())

    # flying / landing wires: one X per bay in the front-spar and rear-spar planes [plan front view]
    xs = [LO_ROOT_X + 0.02, STRUT_X[0], STRUT_X[1]]
    for c in SPAR_C:
        for k in range(2):
            x0, x1 = xs[k], xs[k + 1]
            wires_.append(wire(over_lower(x0, c, 0.02), under_upper(x1, c, -0.02)))
            wires_.append(wire(under_upper(x0 if k else CABANE_X, c, -0.02), over_lower(x1, c, 0.02)))
    static("Wires_Wing_R", "Exterior", merge(wires_))
    static("Wires_Wing_L", "Exterior", merge(wires_).mirrored_x())

    # cabane: four struts from the upper centre section to the top longerons [plan side + front,
    # photo eedaeb0d: varnished wooden struts]
    cab = []
    feet = []
    for c in SPAR_C:
        top_ = under_upper(CABANE_X + 0.05, c)
        s = -top_[1] + 0.05
        z = fus_zs(s)
        foot = (fus_x_at(s, z) - 0.01, -s, z)
        cab.append(mk.strut(foot, top_, 0.07, 0.028, 12, "Mat_Wood_Strut"))
        cab.append(mk.box(foot, (0.04, 0.08, 0.03), "Mat_Steel_Dark"))
        feet.append(foot)
    cab.append(wire(feet[0], under_upper(CABANE_X + 0.05, SPAR_C[1]), False))
    static("Cabane_R", "Exterior", merge(cab))
    static("Cabane_L", "Exterior", merge(cab).mirrored_x())
    cw = [wire((feet[0][0], feet[0][1], feet[0][2]), under_upper(-CABANE_X - 0.05, SPAR_C[0]), False),
          wire((-feet[0][0], feet[0][1], feet[0][2]), under_upper(CABANE_X + 0.05, SPAR_C[0]), False)]
    static("Wires_Cabane", "Exterior", merge(cw))

    # wing-tip protective skids under the lower wing (legend 6) [plan]: cane hoops
    sk = []
    for c0, c1 in ((0.10, 0.45),):
        p0, p1 = wing_pt("Lower", 1.30, c0, False, -0.004), wing_pt("Lower", 1.30, c1, False, -0.004)
        mid = mk.vlerp(p0, p1, 0.5)
        pts = [p0, mk.vadd(mk.vlerp(p0, mid, 0.5), (0, 0, -0.12)), mk.vadd(mid, (0, 0, -0.15)),
               mk.vadd(mk.vlerp(mid, p1, 0.5), (0, 0, -0.12)), p1]
        sk.append(mk.polytube(pts, 0.008, 6, "Mat_Wood_Strut"))
    static("Wing_Skid_R", "Exterior", merge(sk))
    static("Wing_Skid_L", "Exterior", merge(sk).mirrored_x())


# ----------------------------------------------------------------------------------------------
# Undercarriage
# ----------------------------------------------------------------------------------------------
def build_gear():
    half = TRACK / 2
    ay = -AXLE_S
    foot = (half - 0.10, ay, AXLE_Z + 0.04)
    # [plan side view: front leg almost vertical from the fuselage at x 155 px, rear leg to the lower wing root
    # at x 197 px]
    ft = (0.32, -S(155), fus_z_at(S(155), 0.32, False) + 0.01)
    rt = (0.32, -S(197), chord_line_z("Lower", 0.32, -S(197)) - 0.03)
    leg = merge([mk.strut(ft, mk.vadd(foot, (0, 0.04, 0)), 0.075, 0.030, 12, "Mat_Wood_Strut"),
                 mk.strut(rt, mk.vadd(foot, (0, -0.04, 0)), 0.075, 0.030, 12, "Mat_Wood_Strut"),
                 mk.box(foot, (0.05, 0.14, 0.06), "Mat_Steel_Dark"),
                 mk.box(mk.vadd(ft, (0, 0, -0.008)), (0.05, 0.07, 0.016), "Mat_Steel_Dark"),
                 mk.box(mk.vadd(rt, (0, 0, -0.008)), (0.05, 0.07, 0.016), "Mat_Steel_Dark")])
    static("Gear_Legs_R", "Exterior", leg)
    static("Gear_Legs_L", "Exterior", leg.mirrored_x())
    fl, rl = (-ft[0], ft[1], ft[2]), (-rt[0], rt[1], rt[2])
    kr, kl = (foot[0], foot[1] + 0.04, foot[2]), (-foot[0], foot[1] + 0.04, foot[2])
    static("Gear_Bracing_Wires", "Exterior", merge([wire(ft, kl, False), wire(fl, kr, False)]))
    # spreader bar between the V apexes (plan front view)
    static("Gear_Spreader", "Exterior", mk.obox((-foot[0], ay, AXLE_Z + 0.07), (foot[0], ay, AXLE_Z + 0.07),
                                               0.08, 0.03, "Mat_Wood_Strut", up=(0, 0, 1)))

    axle = merge([mk.tube((-half - 0.06, ay, AXLE_Z), (half + 0.06, ay, AXLE_Z), 0.022, 12, "Mat_Steel")]
                 + [mk.torus((sx * xx, ay, AXLE_Z + 0.02), (1, 0, 0), 0.045, 0.012, 14, 6, "Mat_Bungee")
                    for sx in (-1, 1) for xx in (half - 0.17, half - 0.13, half - 0.09)])
    pivot("Gear_Axle", "Exterior", (0.0, ay, AXLE_Z), axle,
          extras={"control": {"axis": "Y", "unit": "m", "min": 0.0, "max": AXLE_TRAVEL, "rest": 0.0,
                              "kind": "suspension_translation"}})

    rm = WHEEL_R - TYRE_R
    tyre = mk.torus((0, 0, 0), (1, 0, 0), rm, TYRE_R, 40, 12, "Mat_Rubber")
    cover = []
    for sgn in (-1.0, 1.0):
        prof = [(rm - 0.002, sgn * 0.032), (rm * 0.75, sgn * 0.045), (rm * 0.45, sgn * 0.058),
                (0.07, sgn * 0.068), (0.05, sgn * 0.072), (1e-4, sgn * 0.074)]
        cover.append(mk.lathe(prof, (0, 0, 0), (1, 0, 0), 32, "Mat_Wheel_Cover"))
        cover.append(mk.tube((sgn * 0.072, 0, 0), (sgn * 0.084, 0, 0), 0.045, 16, "Mat_Steel"))
    wheel = merge([tyre] + cover)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * half, ay, AXLE_Z)
        wm = wheel.copy() if sx > 0 else wheel.mirrored_x()
        wm.translate(o)
        pivot(f"Wheel_Main_{side}", "Gear_Axle", o, wm,
              extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        point(f"Pt_Gear_Contact_Main_{side}", (sx * half, ay, AXLE_Z - WHEEL_R),
              extras={"gear": {"radius_m": WHEEL_R, "strut_travel_m": AXLE_TRAVEL, "spring_axis": "+Y"}})

    # wind-driven generator on the port front leg (legend 4 "pradnica") [plan side view]
    gp = mk.vlerp(fl, (-foot[0], foot[1] + 0.04, foot[2]), 0.25)
    gp = (gp[0] - 0.05, gp[1], gp[2])
    gen = merge([mk.tube((gp[0], gp[1] + 0.06, gp[2]), (gp[0], gp[1] - 0.10, gp[2]), 0.035, 14, "Mat_Steel_Dark"),
                 mk.box((gp[0] + 0.03, gp[1] - 0.02, gp[2]), (0.04, 0.05, 0.03), "Mat_Steel_Dark")])
    static("Generator", "Exterior", gen)
    gpo = (gp[0], gp[1] + 0.075, gp[2])
    gprop = merge([mk.obox((gpo[0] - 0.09, gpo[1], gpo[2]), (gpo[0] + 0.09, gpo[1], gpo[2]), 0.025, 0.005,
                           "Mat_Wood_Prop", up=(0, 1, 0)),
                   mk.sphere(gpo, 0.012, 8, 6, "Mat_Steel")])
    pivot("Generator_Prop", "Exterior", gpo, gprop,
          extras={"control": {"axis": "Y", "unit": "deg", "wraps": True, "kind": "spin"}})

    # tail skid: ash skid with steel shoe on a pivot, bungee [plan side view]
    sp_, st = SKID_PIVOT, SKID_TIP
    nose = (0.0, sp_[1] + 0.12, sp_[2] + 0.03)
    skid = merge([
        mk.obox(nose, st, 0.035, 0.045, "Mat_Wood_Strut", up=(0, 1, 0)),
        mk.obox(mk.vlerp(nose, st, 0.75), mk.vadd(st, (0, -0.01, -0.012)), 0.038, 0.016, "Mat_Steel", up=(0, 1, 0)),
        mk.tube((-0.025, sp_[1], sp_[2]), (0.025, sp_[1], sp_[2]), 0.008, 8, "Mat_Steel"),
    ])
    pivot("Tail_Skid", "Exterior", sp_, skid,
          extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 10.0, "rest": 0.0,
                              "kind": "suspension_rotation", "positive": "tip_up"}})
    # skid post (the side view draws a vertical post and a V of tubes)
    mount = []
    zt_ = fus_zb(-sp_[1] + 0.02)
    for sx in (-1.0, 1.0):
        mount.append(mk.tube((sx * 0.03, sp_[1], sp_[2]), (sx * 0.08, sp_[1] + 0.05, zt_ + 0.005), 0.010, 6, "Mat_Steel_Dark"))
    ym, zm = lerp(sp_[1], st[1], 0.45), lerp(sp_[2], st[2], 0.45)
    mount.append(mk.polytube([(0.0, sp_[1] - 0.12, fus_zb(-sp_[1] + 0.12) + 0.005), (0.0, ym - 0.02, zm + 0.10),
                              (0.0, ym, zm + 0.03)], 0.012, 8, "Mat_Bungee"))
    static("Tail_Skid_Mount", "Exterior", merge(mount))
    point("Pt_Gear_Contact_Tail", (0.0, st[1], st[2] - 0.02),
          extras={"gear": {"radius_m": 0.0, "strut_travel_m": 0.05, "spring_axis": "+Y"}})


# ----------------------------------------------------------------------------------------------
# Engine bay: Hispano-Suiza 8Fb V8 (fixed), radiator core, Vickers; propeller
# ----------------------------------------------------------------------------------------------
def build_engine():
    # crankcase, sump, reduction-less nose housing, bearers [web: direct drive; shape assumed]
    case = merge([
        mk.box((0.0, -0.74, 0.02), (0.30, 0.78, 0.22), "Mat_Engine_Alu"),
        mk.box((0.0, -0.74, -0.16), (0.24, 0.70, 0.16), "Mat_Engine_Alu"),
        mk.tube((0.0, -0.20, 0.0), (0.0, -0.36, 0.0), 0.070, 16, "Mat_Engine_Alu"),
        mk.box((0.0, -0.37, 0.0), (0.24, 0.04, 0.24), "Mat_Engine_Alu"),
        mk.box((0.0, -1.14, 0.06), (0.26, 0.04, 0.30), "Mat_Engine_Alu"),
    ])
    case.smooth_angle = 25.0
    static("Engine_Crankcase", "Engine_Bay", case)
    static("Engine_Bearers", "Engine_Bay",
           merge([mk.obox((sx * 0.20, -0.36, -0.08), (sx * 0.20, -COWL_S1, -0.08), 0.05, 0.08, "Mat_Wood_Strut")
                  for sx in (-1.0, 1.0)]))

    # two monobloc cylinder banks at 90 deg: block, cam box with the black cover standing out of
    # the cowl, exhaust flanges and stubs [photo eedaeb0d: black block with four bright fittings and
    # short stubs on the starboard bank; the port bank shows on the whole-aircraft photo]
    for side, sx in (("R", 1.0), ("L", -1.0)):
        d = bank_dir(sx)
        s0, s1 = bank_extent(sx)
        ro = bank_r_out(sx)
        # outward-down direction, normal to the bank axis in the section plane
        perp = mk.vnorm((sx * math.cos(math.radians(BANK_ANGLE)), 0.0, -math.sin(math.radians(BANK_ANGLE))))

        def P(r, s, off=0.0):
            return (d[0] * r + perp[0] * off, -s, d[2] * r + perp[2] * off)

        block = [mk.loft([[P(r, s, o) for r, o in ((0.12, -0.085), (0.12, 0.085), (ro - 0.07, 0.085), (ro - 0.07, -0.085))]
                          for s in (s0, s1)], "Mat_Engine_Alu", cap_start=True, cap_end=True)]
        # cam box (black) on top of the block
        block.append(mk.loft([[P(r, s, o) for r, o in ((ro - 0.07, -0.06), (ro - 0.07, 0.06), (ro, 0.05), (ro, -0.05))]
                              for s in (s0 + 0.01, s1 - 0.01)], "Mat_Black", cap_start=True, cap_end=True))
        # cylinder water-jacket ribs on the block sides (four cylinders)
        for k in range(4):
            sc = s0 + (s1 - s0) * (k + 0.5) / 4
            block.append(mk.loft([[P(r, sc + ds, o) for r, o in ((0.13, -0.088), (0.13, 0.088), (ro - 0.08, 0.088), (ro - 0.08, -0.088))]
                                  for ds in (-0.004, 0.004)], "Mat_Engine_Alu", cap_start=True, cap_end=True))
        bm = merge(block)
        bm.smooth_angle = 20.0
        static(f"Engine_Bank_{side}", "Engine_Bay", bm)
        # exhaust: four ports on the outer side of the block below the cam box, bright flange and a
        # short stub out through the cowl slot, turned aft and down [photo]
        ex = []
        for k in range(4):
            sc = s0 + (s1 - s0) * (k + 0.5) / 4
            p0 = P(ro - 0.10, sc, 0.085)
            p1 = P(ro - 0.10, sc, 0.13)
            p2 = mk.vadd(P(ro - 0.10, sc + 0.05, 0.19), (0, 0, -0.02))
            ex.append(mk.tube(mk.vadd(p0, mk.vmul(perp, -0.004)), mk.vadd(p0, mk.vmul(perp, 0.010)), 0.034, 12, "Mat_Steel"))
            ex.append(mk.polytube([p0, p1, p2], 0.022, 10, "Mat_Exhaust"))
        static(f"Exhaust_{side}", "Engine_Bay", merge(ex))
        point(f"Pt_Exhaust_{side}", P(ro - 0.10, s0 + (s1 - s0) * 0.875 + 0.05, 0.19))
        # spark plugs and leads on the inner side of the block [assumed: not visible]
        pl = []
        for k in range(4):
            sc = s0 + (s1 - s0) * (k + 0.5) / 4
            p0 = P(ro - 0.12, sc, -0.085)
            pl.append(mk.tube(p0, mk.vadd(p0, mk.vmul(perp, -0.03)), 0.008, 6, "Mat_Black"))
        static(f"Engine_Plugs_{side}", "Engine_Bay", merge(pl))

    # carburettor and induction in the V [assumed: not visible]
    static("Engine_Intake", "Engine_Bay", merge([
        mk.box((0.0, -0.72, 0.24), (0.12, 0.30, 0.10), "Mat_Engine_Alu"),
        mk.tube((0.0, -0.72, 0.18), (0.0, -0.72, 0.30), 0.04, 12, "Mat_Engine_Alu")]))
    # magnetos at the rear [assumed: not visible]
    static("Engine_Magnetos", "Engine_Bay", merge([
        mk.box((sx * 0.10, -1.10, 0.22), (0.07, 0.12, 0.09), "Mat_Black") for sx in (-1.0, 1.0)]))
    # radiator core and hoses behind the grille
    inner = MUST["rad_inner"]
    core = mk.loft([[(x, -FUS_S0 - 0.03, z) for x, z in inner], [(x, -FUS_S0 - 0.14, z) for x, z in inner]],
                   "Mat_Radiator_Core", cap_start=True, cap_end=True)
    core.add(mk.polytube([(0.0, -0.32, 0.40), (0.0, -0.40, 0.42), (0.0, -0.46, 0.34)], 0.025, 8, "Mat_Black"))
    core.add(mk.polytube([(0.0, -0.32, -0.20), (0.0, -0.40, -0.18), (0.0, -0.45, -0.10)], 0.025, 8, "Mat_Black"))
    static("Radiator", "Engine_Bay", core, mods=[("cut", mk.tube((0, 0.0, 0), (0, -0.40, 0), 0.10, 24))])

    # Vickers .303 on the centreline: barrel casing (ventilated jacket), receiver, feed; breech
    # end protrudes into the pilot's cockpit [photo cockpit view; web]
    m0, r1 = GUN_S
    rec0 = 1.50
    parts = [mk.tube((0, -m0 - 0.02, GUN_Z), (0, -rec0, GUN_Z), 0.044, 16, "Mat_Gun_Steel"),
             mk.tube((0, -m0, GUN_Z), (0, -m0 - 0.02, GUN_Z), 0.022, 12, "Mat_Gun_Steel"),
             mk.tube((0, -m0 + 0.004, GUN_Z), (0, -m0, GUN_Z), 0.008, 8, "Mat_Black"),
             mk.box((0, -(rec0 + r1) / 2, GUN_Z), (0.10, r1 - rec0, 0.13), "Mat_Gun_Steel")]
    jl = rec0 - m0
    for k in range(12):
        s = m0 + 0.05 + jl * (k + 0.5) / 12.5
        for a in (60, 180, 300):
            aa = math.radians(a)
            parts.append(mk.tube((0.045 * math.sin(aa), -s, GUN_Z + 0.045 * math.cos(aa)),
                                 (0.047 * math.sin(aa), -s, GUN_Z + 0.047 * math.cos(aa)), 0.007, 6, "Mat_Black"))
    # feed block on the left of the receiver and the belt chute down to the ammunition box
    parts.append(mk.box((-0.07, -1.70, GUN_Z + 0.01), (0.05, 0.08, 0.05), "Mat_Gun_Steel"))
    parts.append(mk.polytube([(-0.09, -1.70, GUN_Z), (-0.13, -1.69, GUN_Z - 0.04), (-0.16, -1.67, GUN_Z - 0.075)],
                             0.015, 6, "Mat_Steel_Dark"))
    g = merge(parts)
    static("Gun_Vickers", "Exterior", g)
    point("Pt_Muzzle_Vickers", (0.0, -m0 + 0.004, GUN_Z))
    MUST["vickers_breech"] = (0.0, -r1, GUN_Z)
    # interrupter gear (C.C. hydraulic in the F.2B: web) - not visible, not modelled

    # propeller: two-blade laminated wood [photo], boss with an 8-bolt metal plate [photo]
    R = PROP_DIAMETER / 2
    pitch = 2.5
    st = [0.06, 0.11, 0.18, 0.28, 0.42, 0.58, 0.74, 0.86, 0.94, 0.98, 1.0]
    chord = [0.13, 0.15, 0.19, 0.22, 0.23, 0.215, 0.19, 0.155, 0.12, 0.08, 0.02]
    thick = [0.10, 0.09, 0.07, 0.05, 0.036, 0.028, 0.021, 0.016, 0.012, 0.009, 0.005]
    rings = []
    for s_, c, t in zip(st, chord, thick):
        r = s_ * R
        beta = math.atan2(pitch, 2 * math.pi * max(r, 0.12))
        ring = []
        n = 12
        for k in range(2 * n):
            a = 2 * math.pi * k / (2 * n)
            cx, ty = 0.5 * c * math.cos(a), 0.5 * t * math.sin(a) * (0.8 + 0.2 * math.cos(a))
            ring.append((cx * math.cos(beta) - ty * math.sin(beta), cx * math.sin(beta) + ty * math.cos(beta), r))
        rings.append(ring)
    blade = mk.loft(rings, "Mat_Wood_Prop", cap_start=True, cap_end=True)
    blade.smooth_angle = 60.0
    blade2 = blade.copy().rotate((0, 1, 0), 180.0)
    hub = merge([
        mk.tube((0, -0.075, 0), (0, 0.055, 0), 0.105, 24, "Mat_Wood_Prop"),
        mk.tube((0, 0.055, 0), (0, 0.068, 0), 0.110, 32, "Mat_Steel"),
        mk.tube((0, -0.088, 0), (0, -0.075, 0), 0.105, 24, "Mat_Steel"),
        mk.lathe([(0.04, 0.068), (0.035, 0.085), (0.02, 0.095), (0.001, 0.098)], (0, 0, 0), (0, 1, 0), 20, "Mat_Steel"),
    ])
    for k in range(8):  # eight bolts on a ring [photo]
        a = math.radians(45.0 * k + 22.5)
        p = (0.078 * math.sin(a), 0.068, 0.078 * math.cos(a))
        hub.add(mk.tube(p, mk.vadd(p, (0, 0.012, 0)), 0.010, 6, "Mat_Steel"))
    # brass ring fitting on one blade near the root [photo]
    hub.add(mk.torus((0.0, 0.0, -0.36), (0, 1, 0), 0.028, 0.006, 16, 4, "Mat_Brass"))
    po = (0.0, -PROP_S, 0.0)
    prop = merge([blade, blade2, hub]).rotate((0, 1, 0), 90.0).translate(po)
    pivot("Prop_1", "Exterior", po, prop, extras={"control": {"axis": "Z", "unit": "deg", "wraps": True,
                                                              "kind": "spin", "positive": "cw_from_pilot"}})
    dsc = mk.disc(po, (0, 1, 0), R, 48, "Mat_Prop_Disc")
    dsc.add(mk.disc(po, (0, -1, 0), R, 48, "Mat_Prop_Disc"))
    node("Prop_1_Disc", "Prop_1", "mesh", origin=po, mesh=dsc, hidden=True, lod=False, keep_normals=True)
    point("Pt_Thrust_1", po)


def build_points():
    point("Pt_Eye", EYE)
    point("Pt_Eye_Observer", EYE_OBS)
    point("Pt_Head_Pivot", (EYE[0], EYE[1] - 0.09, EYE[2] - 0.10))
    point("Pt_Cam_Chase", (0.0, -16.0, 3.2))
    point("Pt_Cam_Tail", (0.0, -8.6, 1.4))
    point("Pt_Cam_Wing_R", (4.9, -1.4, UP_LE_Z + 0.55))
    point("Pt_Cam_Wing_L", (-4.9, -1.4, UP_LE_Z + 0.55))


def build():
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

    # mass budget [plan: empty 938 kg booklet; split ASSUMED except where a web figure is named]
    B = MASS_BUDGET
    B.append(dict(part="engine_hispano_8fb_dry", kg=256.0,  # [web aircraftinvestigation 8Fb calc]
                  nodes=["Engine_Crankcase", "Engine_Bank_L", "Engine_Bank_R", "Engine_Intake", "Engine_Magnetos"]))
    B.append(dict(part="propeller", kg=22.0, nodes=["Prop_1_Mesh"]))
    B.append(dict(part="radiator_and_water", kg=60.0, nodes=["Radiator", "Radiator_Shell", "Radiator_Grille"]))  # 32.4 dry [web] + water
    B.append(dict(part="exhaust_cowl_bearers", kg=32.0,  # 23.6 + 8.1 [web]
                  nodes=["Exhaust_L", "Exhaust_R", "Engine_Bearers", "Cowl_Nose", "Cowl_Top", "Cowl_Belly",
                         "Cowl_Side_L", "Cowl_Side_R"]))
    B.append(dict(part="fuselage_structure", kg=170.0, nodes=["Fuselage"]))
    # starter 5.0 [web] + oil tank, water/oil piping, controls runs [assumed]; between engine and firewall
    B.append(dict(part="engine_systems_starter_oil_tank", kg=26.0, cg=(0.0, -1.12, -0.15), size=(0.6, 0.3, 0.5)))
    B.append(dict(part="upper_wing_ailerons", kg=95.0,
                  nodes=["Wing_Upper_L", "Wing_Upper_R", "Aileron_Upper_L_Mesh", "Aileron_Upper_R_Mesh"]))
    B.append(dict(part="lower_wing_ailerons", kg=90.0,
                  nodes=["Wing_Lower_L", "Wing_Lower_R", "Aileron_Lower_L_Mesh", "Aileron_Lower_R_Mesh",
                         "Lower_Centre_Section"]))
    B.append(dict(part="struts_cabane_wires", kg=30.0,
                  nodes=["Struts_Interplane_L", "Struts_Interplane_R", "Cabane_L", "Cabane_R", "Wires_Wing_L",
                         "Wires_Wing_R"]))
    B.append(dict(part="tailplane_elevators", kg=16.0, nodes=["Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh"]))
    B.append(dict(part="fin_rudder", kg=7.0, nodes=["Stab_V", "Rudder_Mesh"]))
    B.append(dict(part="undercarriage", kg=40.0,  # wheels 26.5 [web]
                  nodes=["Gear_Legs_L", "Gear_Legs_R", "Gear_Spreader", "Gear_Axle_Mesh", "Wheel_Main_L_Mesh",
                         "Wheel_Main_R_Mesh"]))
    B.append(dict(part="tail_skid", kg=5.0, nodes=["Tail_Skid_Mesh", "Tail_Skid_Mount"]))
    B.append(dict(part="fuel_tanks_empty", kg=22.0, nodes=["Fuel_Tank_Main", "Fuel_Tank_Lower"]))
    B.append(dict(part="vickers", kg=14.0, nodes=["Gun_Vickers"]))
    B.append(dict(part="scarff_ring_lewis", kg=19.0,  # ring 5.0 [web] + Lewis ~12 + mount
                  nodes=["Gun_Ring_Base", "Gun_Ring_Mesh", "Gun_Lewis_Mount_Mesh", "Gun_Lewis"]))
    B.append(dict(part="seats_controls_instruments", kg=30.0,
                  nodes=["Seat_Pilot", "Seat_Observer_Mesh", "Ctl_Stick_Mesh", "Instrument_Panel", "Panel_Side_Port"],
                  centreline=True))
    B.append(dict(part="generator", kg=4.0, nodes=["Generator"], centreline=True))
    s_ = sum(b["kg"] for b in B)
    if abs(s_ - EMPTY_KG) > 0.5:
        raise ValueError(f"mass budget: empty parts sum to {s_} kg, booklet empty mass is {EMPTY_KG} kg")
    MUST["empty_parts"] = len(B)
    B.append(dict(part="pilot", kg=80.0, cg=(0.0, -2.45, 0.10), size=(0.45, 0.60, 0.95)))
    B.append(dict(part="observer", kg=80.0, cg=(0.0, -3.10, 0.20), size=(0.45, 0.60, 1.0)))
    B.append(dict(part="fuel", kg=150.0, nodes=["Fuel_Tank_Main", "Fuel_Tank_Lower"]))  # 205 L [web] ~ 150 kg
    B.append(dict(part="oil", kg=12.0, cg=(0.0, -0.90, -0.30), size=(0.3, 0.4, 0.12)))
    B.append(dict(part="ammunition_and_drums", kg=30.0, cg=(0.0, -2.60, 0.10), size=(0.6, 1.0, 0.5)))

    C = COLLIDERS
    C.append(dict(name="COL_Fuselage_capsule", shape="capsule", nodes=["Fuselage", "Cowl_Belly", "Cowl_Top"]))
    for w in ("Upper", "Lower"):
        for sd in ("R", "L"):
            C.append(dict(name=f"COL_Wing_{w}_{sd}_box", shape="box",
                          nodes=[f"Wing_{w}_{sd}", f"Aileron_{w}_{sd}_Mesh"]))
    C.append(dict(name="COL_StabH_box", shape="box", nodes=["Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh"]))
    C.append(dict(name="COL_StabV_box", shape="box", nodes=["Stab_V", "Rudder_Mesh"]))
    # the engine and what is in front of it; the propeller is a part of its own
    C.append(dict(name="COL_Nose_box", shape="box",
                  nodes=["Cowl_Nose", "Radiator", "Engine_Crankcase", "Engine_Bank_L", "Engine_Bank_R"]))
    C.append(dict(name="COL_Gear_box", shape="box",
                  nodes=["Gear_Legs_L", "Gear_Legs_R", "Gear_Axle_Mesh", "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh"]))
    return NODES
