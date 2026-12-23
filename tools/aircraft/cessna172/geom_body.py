"""Fuselage, cowling, windows, doors, propeller, engine, struts, landing gear and anchors of the
Cessna 172S (cessna172). Registers its nodes in geom.NODES; see geom.py for the frame."""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import interp, lerp, merge

A, Z = G.A, G.Z
IDENT = G.IDENT

# ----------------------------------------------------------------------------------------------
# Fuselage sections. Side-view pixel columns of the POH figure 1-1 (sheet 2): top and bottom
# lines (rows), half width from the plan view (129.6 px/m, centre column 770) converted by the
# arm of each column, section exponent by judgement from the front and plan views.
# ----------------------------------------------------------------------------------------------
TOP_PX = [(112, 252), (125, 246), (200, 243), (270, 242), (290, 230), (320, 210), (350, 190),
          (380, 177), (410, 170), (450, 168), (520, 178), (560, 188), (600, 205), (625, 225),
          (660, 250), (700, 272), (760, 274), (900, 271), (1000, 268), (1062, 266), (1110, 274),
          (1160, 290), (1255, 330)]
BOT_PX = [(112, 335), (125, 345), (160, 368), (200, 388), (240, 399), (300, 404), (420, 405),
          (600, 404), (700, 402), (800, 399), (900, 394), (1000, 389), (1060, 383), (1110, 378),
          (1160, 372), (1255, 362)]
HW = [(112, 0.30), (125, 0.34), (160, 0.40), (200, 0.45), (240, 0.48), (270, 0.50), (300, 0.51),
      (340, 0.52), (420, 0.52), (520, 0.52), (570, 0.51), (610, 0.49), (650, 0.46), (700, 0.42),
      (760, 0.36), (850, 0.31), (950, 0.25), (1050, 0.17), (1110, 0.12), (1160, 0.09),
      (1255, 0.04)]
EXPO = [(112, 2.3), (200, 2.5), (270, 2.8), (340, 3.2), (560, 3.2), (650, 2.8), (760, 2.4),
        (1255, 2.2)]
FUS_X0, FUS_X1 = 112, 1255
FIREWALL_ARM = 0.0
N_RING = 56


def _at(table, xp):
    return interp(xp, table)


def sec_at(arm):
    xp = (arm - G.ARM0) / G.PX_M + G.X0_PX
    xp = min(max(xp, FUS_X0), FUS_X1)
    zt = Z(_at(TOP_PX, xp))
    zb = Z(_at(BOT_PX, xp))
    return _at(HW, xp), zt, zb, _at(EXPO, xp)


def fus_x_at(arm, z):
    """Half width of the skin at arm and height z (0 outside the section)."""
    hw, zt, zb, n = sec_at(arm)
    zc, hh = (zt + zb) / 2, (zt - zb) / 2
    r = abs((z - zc) / hh)
    if r >= 1.0:
        return 0.0
    return hw * (1.0 - r ** n) ** (1.0 / n)


def skin(arm, z, side=1.0, off=0.0):
    return (side * (fus_x_at(arm, z) + off), -arm, z)


def ring_at(arm, scale=1.0):
    hw, zt, zb, n = sec_at(arm)
    zc, hh = (zt + zb) / 2, (zt - zb) / 2
    pts = []
    for k in range(N_RING):
        th = 2 * math.pi * k / N_RING
        c, s = math.cos(th), math.sin(th)
        x = hw * math.copysign(abs(c) ** (2 / n), c)
        z = zc + hh * math.copysign(abs(s) ** (2 / n), s)
        pts.append((x * scale, -arm, zc + (z - zc) * scale))
    return pts


FUS_ARMS = sorted(set(
    [A(x) for x in (112, 125, 160, 200, 240, 270, 300, 340, 380)]
    + [0.0, 0.19, 0.40, 0.64, 0.89, 1.08, 1.30, 1.45, 1.73, 1.80, 2.10, 2.41, 2.60, 2.80, 3.1]
    + [A(x) for x in (760, 850, 950, 1050, 1110, 1160, 1210, 1255)]))

WS = (0.19, 1.08)  # windshield arms
RW = (2.41, 2.82)  # rear window arms
K_TOP = [k for k in range(N_RING) if 52.0 <= (360.0 * k / N_RING) <= 128.0]
K_RW = [k for k in range(N_RING) if 62.0 <= (360.0 * k / N_RING) <= 118.0]


_RING_CACHE = {}


def _zx(arm, k):
    key = round(arm, 6)
    if key not in _RING_CACHE:
        _RING_CACHE[key] = ring_at(arm)
    p = _RING_CACHE[key][k]
    return p[0], p[2]


SIDE_WIN = (0.93, 2.41)  # arms of the cabin side windows, front door glass and rear quarter window
SIDE_WIN_Z = (1.31, 1.88)
B_PILLAR = (1.745, 1.805)


def fus_paint_fn(arm_a, arm_b, k):
    am = (arm_a + arm_b) / 2
    if WS[0] <= am <= WS[1] and k in K_TOP:
        return "Mat_Glass"
    if RW[0] <= am <= RW[1] and k in K_RW:
        return "Mat_Glass"
    xa, za = _zx(arm_a, k)
    xb, zb = _zx(arm_b, k)
    x, z = (xa + xb) / 2, (za + zb) / 2
    if (SIDE_WIN[0] <= am <= SIDE_WIN[1] and SIDE_WIN_Z[0] <= z <= SIDE_WIN_Z[1] and abs(x) > 0.25
            and not B_PILLAR[0] <= am <= B_PILLAR[1]):
        return "Mat_Glass"
    return "Mat_White"


def build_fuselage():
    arms = FUS_ARMS
    rings = [ring_at(a) for a in arms]
    m = mk.loft(rings, "Mat_White", cap_start=True, cap_end=True)
    nq = (len(arms) - 1) * N_RING
    for i in range(len(arms) - 1):
        for k in range(N_RING):
            m.fm[i * N_RING + k] = fus_paint_fn(arms[i], arms[i + 1], k)
    nf = next(i for i, a in enumerate(arms) if a >= -G.EPS and a <= G.EPS)  # ring at the firewall
    keep_c = [i * N_RING + k for i in range(nf) for k in range(N_RING)] + [nq]
    keep_f = [i * N_RING + k for i in range(nf, len(arms) - 1) for k in range(N_RING)] + [nq + 1]
    cow = _subset(m, keep_c)
    fus = _subset(m, keep_f)
    # closing faces at the firewall: the cowling aft, the fuselage front
    for part, rev in ((cow, False), (fus, True)):
        idx = []
        for k in range(N_RING):
            p = rings[nf][k]
            idx.append(len(part.v))
            part.v.append(p)
        part.face(tuple(idx) if not rev else tuple(reversed(idx)), "Mat_Interior_Grey")
    for part in (cow, fus):
        mk.weld(part)
        part.smooth_angle = 38.0
    return fus, cow, arms, rings


def _subset(m, keep):
    out = mk.Mesh(m.mat)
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


# ----------------------------------------------------------------------------------------------
# Decals and panels on the skin: ribbons along (arm, z) polylines and rounded patches
# ----------------------------------------------------------------------------------------------
def ribbon(path, width, mat, side=1.0, off=0.002, closed=False):
    """Band of the given width centred on the (arm, z) polyline path, on the skin."""
    n = len(path)
    pts = path + ([path[0]] if closed else [])
    rows = []
    for i, (a, z) in enumerate(pts):
        if closed:
            p0, p1 = pts[i - 1] if i > 0 else pts[-2], pts[(i + 1) % len(pts)] if i < len(pts) - 1 else pts[1]
        else:
            p0, p1 = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        da, dz = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(da, dz) or 1.0
        na, nz = -dz / ln, da / ln
        rows.append([skin(a + na * width / 2, z + nz * width / 2, side, off),
                     skin(a - na * width / 2, z - nz * width / 2, side, off)])
    m = mk.loft(rows, mat, closed=False)
    m.smooth_angle = 60.0
    return m


def patch(a0, a1, z0, z1, mat, side=1.0, off=0.002, rnd=0.45, nu=8, nv=8, shear=0.0):
    """Rounded rectangle on the skin; shear moves the top edge aft by `shear` metres."""
    def fn(u, v):
        x, y = 2 * u - 1, 2 * v - 1
        dx, dy = x * math.sqrt(max(1 - y * y / 2, 0)), y * math.sqrt(max(1 - x * x / 2, 0))
        px, py = lerp(x, dx, rnd), lerp(y, dy, rnd)
        a = (a0 + a1) / 2 + px * (a1 - a0) / 2 + shear * (py + 1) / 2
        z = (z0 + z1) / 2 + py * (z1 - z0) / 2
        return skin(a, z, side, off)
    m = mk.sheet(fn, nu, nv, mat)
    if side < 0:
        m = _flip(m)
    m.smooth_angle = 60.0
    return m


def _flip(m):
    out = mk.Mesh(m.mat)
    out.v = list(m.v)
    out.smooth_angle = m.smooth_angle
    for i, f in enumerate(m.f):
        out.face(tuple(reversed(f)), m.fm[i], None)
    return out


def outline(a0, a1, z0, z1, width, mat, side=1.0, rnd=0.35, shear=0.0, off=0.0015):
    pts = []
    n = 6
    def corner(cx, cz, ang0):
        return [(cx + r * math.cos(math.radians(ang0 + 90 * t / n)),
                 cz + r * math.sin(math.radians(ang0 + 90 * t / n))) for t in range(n + 1)]
    r = rnd * min(a1 - a0, z1 - z0) / 2
    r = max(min(r, 0.12), 0.01)
    path = (corner(a1 - r, z1 - r, 0) + corner(a0 + r, z1 - r, 90) + corner(a0 + r, z0 + r, 180)
            + corner(a1 - r, z0 + r, 270))
    path = [(a + shear * (z - z0) / (z1 - z0), z) for a, z in path]
    return ribbon(path, width, mat, side, off, closed=True)


# ----------------------------------------------------------------------------------------------
def build_exterior_body():
    fus, cow, arms, rings = build_fuselage()
    G.static("Fuselage", "Exterior", fus)
    G.static("Cowling", "Exterior", cow)
    MUST = G.MUST

    # ---- livery: dark red / gold stripes (Cessna factory Skyhawk scheme as in the reference photo)
    def side_decals(side):
        out = []
        # long stripe from the cowl, under the windows, up the tail cone to the fin
        s1 = [(A(125), Z(318)), (A(200), Z(316)), (A(300), Z(312)), (A(420), Z(318)),
              (A(520), Z(322)), (A(640), Z(322)), (A(800), Z(316)), (A(950), Z(305)),
              (A(1040), Z(297)), (A(1100), Z(292))]
        out.append(ribbon(s1, 0.045, "Mat_Red", side, 0.0035))
        s2 = [(a, z - 0.055) for a, z in s1]
        out.append(ribbon(s2, 0.028, "Mat_Gold", side, 0.0035))
        # the swoosh across the cabin side
        sw = [(A(320), Z(292)), (A(400), Z(285)), (A(470), Z(293)), (A(520), Z(312)),
              (A(560), Z(330)), (A(620), Z(340))]
        out.append(ribbon(sw, 0.05, "Mat_Red", side, 0.0035))
        return out

    for side, nm in ((1.0, "R"), (-1.0, "L")):
        static_mesh = merge(side_decals(side))
        static_mesh.smooth_angle = 60.0
        G.static(f"Livery_{nm}", "Exterior", static_mesh, lod=True, keep_normals=True)

    # ---- windows and doors
    glass = "Mat_Glass"
    door_a0, door_a1, door_z0, door_z1 = 0.90, 1.74, 0.68, 1.69
    for side, nm in ((1.0, "R"), (-1.0, "L")):
        rear = merge([
            patch(1.80, 2.43, 1.27, 1.58, glass, side, 0.0, rnd=0.5),
            outline(1.80, 2.43, 1.27, 1.58, 0.012, "Mat_Black", side, 0.6),
        ])
        G.static(f"Window_Rear_{nm}", "Exterior", rear, keep_normals=True)
    # baggage door outline (left side only), outlines of the doors
    G.static("Panel_Lines", "Exterior", keep_normals=True, mesh=merge([
        outline(2.38, 2.83, 0.60, 1.18, 0.004, "Mat_Black", -1.0, 0.25),
        outline(door_a0, door_a1, door_z0, door_z1, 0.004, "Mat_Black", 1.0, 0.1),
        outline(door_a0, door_a1, door_z0, door_z1, 0.004, "Mat_Black", -1.0, 0.1),
        outline(0.95, 1.73, 1.32, 1.87, 0.012, "Mat_Black", 1.0, 0.3),
        outline(0.95, 1.73, 1.32, 1.87, 0.012, "Mat_Black", -1.0, 0.3),
        ribbon([(A(270), Z(240)), (A(270), Z(330))], 0.004, "Mat_Black", 1.0, 0.0015),
        ribbon([(A(270), Z(240)), (A(270), Z(330))], 0.004, "Mat_Black", -1.0, 0.0015),
    ]))
    for side, nm in ((1.0, "R"), (-1.0, "L")):
        door_pivot(side, nm, door_a0, door_a1, door_z0, door_z1)

    # ---- the registration, fuselage sides (texture atlas, see textures.py)
    rect = G.MUST["uv"]["reg_fuselage"]
    for side, nm in ((1.0, "R"), (-1.0, "L")):
        a0, a1, z0, z1 = A(800), A(960), Z(352), Z(300)
        z1 = z0 + (a1 - a0) * (rect[3] - rect[1]) / (rect[2] - rect[0]) * G.MUST.get("reg_aspect", 0.5)
        r = rect if side < 0 else (rect[2], rect[1], rect[0], rect[3])  # reads forward->aft from outside
        def fn(u, v, a0=a0, a1=a1, z0=z0, z1=z1, side=side):
            return skin(lerp(a0, a1, u), lerp(z0, z1, v), side, 0.004)
        m = mk.sheet(fn, 6, 2, "Mat_Markings",
                     lambda u, v, r=r: (lerp(r[0], r[2], u), lerp(r[1], r[3], v)))
        if side < 0:
            m = _flip_uv(m)
        G.static(f"Registration_{nm}", "Exterior", m, keep_normals=True)


def _flip_uv(m):
    out = mk.Mesh(m.mat)
    out.v = list(m.v)
    out.smooth_angle = m.smooth_angle
    for i, f in enumerate(m.f):
        out.face(tuple(reversed(f)), m.fm[i], tuple(reversed(m.fuv[i])) if m.fuv[i] else None)
    return out


def door_pivot(side, nm, a0, a1, z0, z1):
    """Cabin door: outer panel with the window, inner trim and rim; hinged at the forward edge."""
    th = 0.028
    n = 8

    def surf(u, v, inset=0.0, rnd=0.12):
        x, y = 2 * u - 1, 2 * v - 1
        dx, dy = x * math.sqrt(max(1 - y * y / 2, 0)), y * math.sqrt(max(1 - x * x / 2, 0))
        px, py = lerp(x, dx, rnd), lerp(y, dy, rnd)
        a = (a0 + a1) / 2 + px * (a1 - a0) / 2
        z = (z0 + z1) / 2 + py * (z1 - z0) / 2
        p = skin(a, z, side, -inset)
        return p

    zw = 1.30  # window sill
    def panel(vlo, vhi, mat, inset, flip):
        m = mk.sheet(lambda u, v: surf(u, lerp(vlo, vhi, v), inset), n, 4, mat)
        return _flip(m) if (side < 0) != flip else m
    lower = panel(0.0, (zw - z0) / (z1 - z0), "Mat_White", -0.004, False)
    upper = panel((zw - z0) / (z1 - z0), 1.0, "Mat_Glass", -0.004, False)
    inner = panel(0.0, 1.0, "Mat_Interior_Grey", th, True)
    # rim: loop around the outline
    loop = []
    for u, v in [(t / 12, 0) for t in range(13)] + [(1, t / 12) for t in range(1, 13)] \
            + [(1 - t / 12, 1) for t in range(1, 13)] + [(0, 1 - t / 12) for t in range(1, 12)]:
        loop.append((u, v))
    outer_ring = [surf(u, v, -0.004) for u, v in loop]
    inner_ring = [surf(u, v, th) for u, v in loop]
    rim = mk.loft([outer_ring, inner_ring], "Mat_Interior_Grey")
    if side < 0:
        rim = _flip(rim)
    door = merge([lower, upper, inner, rim])
    door.smooth_angle = 35.0
    hinge_a = a0
    h0 = skin(hinge_a, z0, side, 0.0)
    h1 = skin(hinge_a, z1, side, 0.0)
    hd = mk.vsub(h1, h0)
    t = (0.0, -1.0, 0.0)  # free edge points aft
    G.pivot(f"Door_{nm}", "Exterior", h0, door, hinge_axes=G.door_frame(hd, t), keep_normals=True,
            extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 70.0, "rest": 0.0,
                                "kind": "door", "positive": "opens_outward"}}, lod=True)
    G.MUST.setdefault("doors", []).append(f"Door_{nm}")
    G.MUST.setdefault("door_cutters", []).append((nm, side, a0, a1, z0, z1))


def door_cutter(side, a0, a1, z0, z1):
    """Prism through the skin along X for the door opening (used by the build's boolean)."""
    x0, x1 = (0.2, 0.9) if side > 0 else (-0.9, -0.2)
    pts = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
    ring_a = [(x0, -a, z) for a, z in pts]
    ring_b = [(x1, -a, z) for a, z in pts]
    m = mk.loft([ring_a, ring_b], "Mat_White", cap_start=True, cap_end=True)
    return m
