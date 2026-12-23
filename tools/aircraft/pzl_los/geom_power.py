"""Nacelles, engines, propellers, undercarriage and tail skid of the PZL.37B Łoś (pzl_los). Same frame as geom.py."""

import math

import geom as G
import plan_data as P
from lib import meshkit as mk
from lib.meshkit import lerp, merge

NX, TZ = P.NAC_X, P.THRUST_Z
C0, C1 = P.COWL
L0, L1 = P.COLLAR
_HW, _ZT, _ZB = (G.curve([(r[0], r[k]) for r in P.NAC]) for k in (1, 2, 3))
SHELL = [("solidify", 0.004, "Mat_Interior")]


def _swing(p, q):
    """Angle about +X that turns the direction from the pivot p to the axle q (s, z) onto its retracted place."""
    s, z = P.st(4.96), P.la(-0.57)  # centre of the wheels in the bay [plan]
    a = math.atan2(q[1] - p[1], -(q[0] - p[0]))
    b = math.atan2(z - p[1], -(s - p[0]))
    d = math.degrees(b - a)
    return round(d - 360.0 if d > 180 else d + 360.0 if d < -180 else d, 1)


MAIN_RETRACT = _swing(P.MAIN_PIVOT, P.MAIN_AXLE) - 3.7  # clear of the shut doors


def nac_ring(s, n=44):
    """Section of the nacelle: half ellipses about the thrust line, starting at the top."""
    w, zt, zb = max(_HW(s), 1e-4), _ZT(s), _ZB(s)
    zc, h = (zt + zb) / 2, max((zt - zb) / 2, 1e-4)
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        out.append((NX - w * math.sin(a), -s, TZ + zc + h * math.cos(a)))
    return out


def nac_bottom(s, x):
    u = min(abs(x - NX) / _HW(s), 1.0)
    return TZ + (_ZT(s) + _ZB(s)) / 2 - (_ZT(s) - _ZB(s)) / 2 * math.sqrt(1 - u * u)


def cowl_r(s):
    return _COWL(s)


_COWL = G.curve([(C0 + a, P.la(b)) for a, b in ((0.03, 0.628), (0.07, 0.662), (0.14, 0.702), (0.22, 0.731), (0.32, 0.745), (0.44, 0.742), (0.56, 0.725),
                                                (0.68, 0.700), (0.78, 0.684), (C1 - C0, 0.680))])


def dirs(n, phase=0.0):
    return [(math.sin(a), 0.0, math.cos(a)) for a in (2 * math.pi * (k + phase) / n for k in range(n))]


def ax(s, r=0.0, d=(0, 0, 1)):
    return (NX + r * d[0], -s, TZ + r * d[2])


def build_power():
    _nacelle()
    _cowl()
    _exhaust_and_scoop()
    _engine()
    _propellers()


def open_lathe(prof, mat, segs=56):
    """Turned shell round the thrust line from (radius, station) points, open at both ends."""
    m = mk.lathe([(r, -s) for r, s in prof], (NX, 0.0, TZ), (0, 1, 0), segs, mat)
    caps = (prof[0][0] > 1e-9) + (prof[-1][0] > 1e-9)
    m.f, m.fm, m.fuv = m.f[:-caps], m.fm[:-caps], m.fuv[:-caps]
    return m


def _nacelle():
    end = P.NAC[-1][0]
    sts = G.stations(P.st(3.0), P.st(5.6), 0.13) + G.stations(P.st(5.6), P.st(6.2), 0.09)[1:] + [P.st(v) for v in (6.24, 6.28, 6.31, 6.33, 6.345)] + [end]
    m = mk.weld(mk.loft([nac_ring(s) for s in sts], "Mat_Skin", cap_end=True), 1e-6)
    m.fm = ["Mat_Skin"] * len(m.f)
    low = lambda c, n: c[2] < -0.62 and n[2] < 0.05
    leaves = {}
    s0, s1, w = P.LEG_DOOR
    G.cut(m, G.prism([(NX - w, s0), (NX + w, s0), (NX + w, s1), (NX - w, s1)], "z"), "leg", low)
    s0, s1, w = P.FRONT_DOOR
    for tag, k in (("frontIn", -1.0), ("frontOut", 1.0)):
        G.cut(m, G.prism([(NX, s0), (NX + k * w, s0), (NX + k * w, s1), (NX, s1)], "z"), tag, low)
    s0, s1, w = P.REAR_DOOR
    for tag, k in (("rearIn", -1.0), ("rearOut", 1.0)):  # their rear corners are cut off [plan]
        G.cut(m, G.prism([(NX, s0), (NX + k * w, s0), (NX + k * w, s1 - 0.42), (NX + k * 0.17, s1), (NX, s1)], "z"), tag, low)
    for t in ("leg", "frontIn", "frontOut", "rearIn", "rearOut"):
        leaves[t], m = G.take(m, t)
    m.smooth_angle = 40.0
    G.both(lambda side, sx: G.static(f"Nacelle_{side}", "Exterior", G.sided(m, sx), mods=SHELL))

    def leaf(name, part, a, b, free, open_deg):
        """Door hinged along a-b, its free edge towards `free`."""
        part.set_mat("Mat_Skin")
        part.smooth_angle = 40.0

        def make(side, sx):
            pa, pb = ((sx * p[0], p[1], p[2]) for p in (a, b))
            G.pivot(name.format(side), "Exterior", pa, G.sided(part, sx), mods=SHELL,
                    hinge_axes=G.door_frame(mk.vsub(pb, pa), (sx * free[0], free[1], free[2])), extras=G.control("X", 0.0, open_deg, "door", "open"))
        G.both(make)
    s0, s1, w = P.LEG_DOOR
    z = nac_bottom(s0, NX)
    leaf("Gear_Door_Leg_{}", leaves["leg"], (NX - w, -s0, z), (NX + w, -s0, z), (0.0, -1.0, 0.0), 62.0)
    for name, (s0, s1, w), deg, tag in (("Gear_Door_Front", P.FRONT_DOOR, 72.0, "front"), ("Gear_Door_Rear", P.REAR_DOOR, 84.0, "rear")):
        s1 = s1 - 0.42 if tag == "rear" else s1
        for part, k in (("In", -1.0), ("Out", 1.0)):
            x = NX + k * w
            leaf(f"{name}_{{}}_{part}", leaves[tag + part], (x, -s0, nac_bottom(s0, x)), (x, -s1, nac_bottom(s1, x)), (-k, 0.0, 0.0), deg)

    parts = [mk.tube((NX, -P.st(4.02), TZ + _ZT(P.st(4.02)) - 0.02), (NX, -P.st(4.02), TZ + _ZT(P.st(4.02)) + 0.085), 0.008, 8, "Mat_Lamp_Red"),  # shows that the leg is down
             mk.lathe([(0.052, -0.004), (0.050, 0.006), (1e-4, 0.010)], (NX + 0.21, -P.st(3.0), TZ + 0.565), mk.vnorm((0.36, 0.0, 1.0)), 18, "Mat_Alu", hint=(0, 1, 0))]
    fit = merge(parts)
    fit.smooth_angle = 35.0
    G.both(lambda side, sx: G.static(f"Nacelle_Fittings_{side}", "Exterior", G.sided(fit, sx)))
    # parachute flares in the pointed end of each nacelle: a small hatch below [description; place assumed]
    s = P.st(6.02)
    hatch = mk.disc((NX, -s, nac_bottom(s, NX) - 0.004), (0.0, -0.45, -0.89), 0.075, 18, "Mat_Steel_Dark", up=(0, 1, 0))
    G.both(lambda side, sx: G.static(f"Flare_Hatch_{side}", "Exterior", G.sided(hatch, sx)))


def _cowl():
    """Cowling in one swelling ring; its front rim is the collector of the exhaust gases [photo, plan]."""
    o = P.OPENING_R
    ring = [(o + 0.030, C0 + 0.200), (o + 0.006, C0 + 0.150), (o, C0 + 0.095), (o + 0.010, C0 + 0.045), (o + 0.026, C0 + 0.016), (o + 0.043, C0 + 0.002), (o + 0.056, C0 + 0.008),
            (_COWL(C0 + 0.03), C0 + 0.03), (_COWL(C0 + 0.05), C0 + 0.05), (_COWL(C0 + 0.075), C0 + 0.075), (_COWL(C0 + 0.105), C0 + 0.105), (_COWL(C0 + 0.13), C0 + 0.13)]
    rim = open_lathe(ring, "Mat_Exhaust", 60)
    rim.smooth_angle = 45.0
    body = [(_COWL(s) + (0.003 if 0 < i else -0.004), s) for i, s in enumerate([C0 + 0.131, C0 + 0.134, *G.stations(C0 + 0.16, C1, 0.055)])]
    shell = open_lathe(body, "Mat_Skin", 60)
    shell.smooth_angle = 40.0
    # the ring behind the cowling: the cooling air leaves between the two
    band = open_lathe([(P.la(0.560), L0 - 0.075), (P.la(0.585), L0 + 0.004), (P.la(0.600), L0 + 0.10), (P.la(0.612), L0 + 0.20), (P.la(0.622), L1 - 0.004), (P.la(0.596), L1)], "Mat_Skin", 56)
    band.smooth_angle = 40.0
    G.both(lambda side, sx: (G.static(f"Cowl_Ring_{side}", "Exterior", G.sided(rim, sx)),
                             G.static(f"Cowl_{side}", "Exterior", G.sided(shell, sx), mods=[("solidify", 0.005, "Mat_Steel_Dark")]),
                             G.static(f"Cowl_Collar_{side}", "Exterior", G.sided(band, sx), mods=[("solidify", 0.004, "Mat_Steel_Dark")])))


def _exhaust_and_scoop():
    """Exhaust outlet with its louvred heat exchanger outboard above, carburettor air scoop below."""
    a0, a1 = math.radians(37.0), math.radians(70.0)  # from the top towards the wing tip
    n = 8

    def shell(s, r, a):
        return (NX + r * math.sin(a), -s, TZ + r * math.cos(a))
    rows = []
    for s, h in ((C0 + 0.20, 0.0), (C0 + 0.225, 0.030), (C0 + 0.30, 0.050), (C0 + 0.66, 0.062), (C0 + 0.80, 0.070), (C0 + 0.86, 0.070)):
        rows.append([shell(s, _COWL(s) + 0.004 + h * (0.0 if k in (0, n) else 0.85 if k in (1, n - 1) else 1.0), lerp(a0, a1, [0, 0.02, 0.10, 0.3, 0.5, 0.7, 0.9, 0.98, 1][k])) for k in range(n + 1)])
    box = mk.loft(rows, "Mat_Steel_Dark", closed=False)
    parts = [box]
    for i in range(5):  # louvres
        s = C0 + 0.31 + 0.068 * i
        for u0, u1 in ((0.14, 0.48), (0.52, 0.86)):
            r = _COWL(s) + 0.056 + 0.012 * i / 5
            pts = [[shell(s, r, lerp(a0, a1, lerp(u0, u1, k / 5))) for k in range(6)], [shell(s + 0.050, r + 0.016, lerp(a0, a1, lerp(u0, u1, k / 5))) for k in range(6)],
                   [shell(s + 0.052, r - 0.004, lerp(a0, a1, lerp(u0, u1, k / 5))) for k in range(6)]]
            parts.append(mk.loft(pts, None, closed=False, ring_mats=lambda i_, j_: "Mat_Steel_Dark" if i_ == 0 else "Mat_Black"))
    # flattened end of the exhaust pipe, open to the rear
    s0, s1 = C0 + 0.70, C0 + 0.93
    rings = []
    for s, k in ((s0, 1.0), (s1, 1.0), (s1, 0.86), (s0 + 0.10, 0.86)):
        ring = []
        for j in range(20):
            q = 2 * math.pi * j / 20
            a = lerp(a0, a1, 0.5) + k * math.radians(12.5) * math.copysign(abs(math.cos(q)) ** 0.7, math.cos(q))
            ring.append(shell(s, _COWL(min(s, C1)) + 0.058 + k * 0.044 * math.copysign(abs(math.sin(q)) ** 0.7, math.sin(q)), a))
        rings.append(ring)
    parts.append(mk.loft(rings, None, cap_end=True, ring_mats=lambda i_, j_: "Mat_Exhaust" if i_ < 2 else "Mat_Black"))
    parts[-1].fm[-1] = "Mat_Black"
    ex = merge(parts)
    ex.smooth_angle = 35.0
    am = lerp(a0, a1, 0.5)
    G.MUST["exhaust_end"] = shell(s1, _COWL(C1) + 0.058, am)

    # scoop: a duct that hangs below the cowling, open in front, faired backwards into the nacelle [plan, photo]
    def ring(s, w, z0, z1, k=1.0):
        out = []
        for j in range(24):
            q = 2 * math.pi * j / 24
            c, d = math.cos(q), math.sin(q)
            out.append((NX + k * w * math.copysign(abs(c) ** 0.6, c), -s, TZ + (z0 + z1) / 2 + k * (z1 - z0) / 2 * math.copysign(abs(d) ** 0.6, d)))
        return out
    prof = [(2.37, 0.118, -0.945, -0.765), (2.39, 0.130, -0.958, -0.75), (2.46, 0.138, -0.965, -0.735), (2.62, 0.142, -0.955, -0.69), (2.80, 0.140, -0.915, -0.62),
            (2.95, 0.128, -0.850, -0.56), (3.06, 0.105, -0.775, -0.52), (3.13, 0.070, -0.700, -0.52)]
    prof = [(P.st(s), w, P.la(a), P.la(b)) for s, w, a, b in prof]
    rings = [ring(P.st(2.62), 0.118, P.la(-0.935), P.la(-0.76), 0.9), ring(P.st(2.39), 0.118, P.la(-0.945), P.la(-0.765), 0.9)] + [ring(*p) for p in prof]
    sc = mk.loft(rings, None, cap_start=True, cap_end=True, ring_mats=lambda i, j: "Mat_Black" if i == 0 else "Mat_Skin")
    sc.fm[-1] = "Mat_Skin"
    sc.smooth_angle = 50.0
    G.both(lambda side, sx: (G.static(f"Exhaust_{side}", "Exterior", G.sided(ex, sx)), G.static(f"Carb_Scoop_{side}", "Exterior", G.sided(sc, sx))))


def _engine():
    """PZL Pegaz XX: nine cylinders in one row, four valves a head, two pushrod tubes in front [photo of the museum's engine]."""
    front = P.st(2.06)
    row = P.st(2.40)
    parts = [mk.lathe([(0.075, front - 0.03), (0.135, front - 0.01), (0.165, front + 0.03), (0.200, front + 0.10), (0.255, front + 0.16), (0.275, front + 0.20), (0.285, row - 0.02),
                       (0.285, row + 0.12), (0.255, row + 0.17), (0.300, row + 0.22), (0.330, row + 0.27), (0.330, row + 0.36), (0.250, row + 0.42)],
                      (NX, 0, TZ), (0, -1, 0), 36, "Mat_Engine_Grey")]
    for d in dirs(18, 0.5):
        parts.append(mk.tube(ax(front + 0.165, 0.265, d), ax(front + 0.19, 0.265, d), 0.010, 6, "Mat_Steel"))
    for d in dirs(9):
        side = (d[2], 0.0, -d[0])
        parts.append(mk.tube(ax(row, 0.27, d), ax(row, 0.575, d), 0.082, 14, "Mat_Engine_Black"))
        for f in range(9):
            r = 0.335 + 0.026 * f
            parts.append(mk.tube(ax(row, r, d), ax(row, r + 0.007, d), 0.112, 14, "Mat_Engine_Black"))
        for f in range(6):  # deeper fins of the head
            r = 0.572 + 0.017 * f
            parts.append(mk.tube(ax(row, r, d), ax(row, r + 0.006, d), 0.122 - 0.004 * f, 14, "Mat_Engine_Black"))
        parts.append(mk.tube(ax(row, 0.565, d), ax(row, 0.678, d), 0.098, 14, "Mat_Engine_Black", 0.070))
        for e in (-1, 1):
            h = mk.vadd(ax(row - 0.045, 0.672, d), mk.vmul(side, 0.052 * e))
            parts.append(mk.obox(mk.vadd(h, (0, 0.05, 0)), mk.vadd(h, (0, -0.115, 0)), 0.030, 0.034, "Mat_Engine_Grey", up=d))
            b = mk.vadd(ax(front + 0.17, 0.225, d), mk.vmul(side, 0.030 * e))
            parts.append(mk.tube(b, mk.vadd(h, (0, 0.055, 0)), 0.0095, 8, "Mat_Steel"))
            # exhaust ports lead forwards to the collector ring
            p = mk.vadd(ax(row - 0.10, 0.600, d), mk.vmul(side, 0.060 * e))
            parts.append(mk.polytube([p, mk.vadd(ax(row - 0.17, 0.590, d), mk.vmul(side, 0.060 * e)), mk.vadd(ax(C0 + 0.12, 0.588, d), mk.vmul(side, 0.056 * e))], 0.026, 8, "Mat_Exhaust"))
        parts.append(mk.polytube([ax(front + 0.13, 0.215, d), ax(front + 0.10, 0.30, d), ax(row - 0.12, 0.56, d)], 0.006, 5, "Mat_Steel_Dark"))
        parts.append(mk.tube(ax(row + 0.31, 0.32, d), ax(row + 0.10, 0.565, d), 0.026, 8, "Mat_Steel_Dark"))  # induction pipes
    eng = merge(parts)
    eng.smooth_angle = 40.0
    fire = P.st(3.10)
    mount = [mk.tube(ax(row + 0.30, 0.33, d), ax(fire, 0.46, e), 0.014, 6, "Mat_Steel") for d, e in zip(dirs(9, 0.5), dirs(9))]
    mount.append(mk.lathe([(1e-3, fire), (0.555, fire), (0.555, fire + 0.006), (1e-3, fire + 0.006)], (NX, 0, TZ), (0, -1, 0), 32, "Mat_Steel_Dark"))
    mm = merge(mount)
    mm.smooth_angle = 35.0
    tank = mk.tube((NX, -P.st(3.16), TZ + 0.30), (NX, -P.st(3.55), TZ + 0.30), 0.21, 20, "Mat_Alu")  # oil, 115 l; place assumed

    def make(side, sx):
        G.static(f"Engine_{side}", "Engine_Bay", G.sided(eng, sx))
        G.static(f"Engine_Mount_{side}", "Engine_Bay", G.sided(mm, sx))
        G.static(f"Oil_Tank_{side}", "Engine_Bay", G.sided(tank, sx))
    G.both(make)


def _propellers():
    """PZL-Hamilton, three blades of light alloy with a pointed spinner; both turn clockwise seen from behind."""
    R = P.PROP_D / 2
    pitch = 2.95  # of the coarse setting at rest, m [the flight data's]
    #      r/R    chord  thickness
    tab = [(0.150, 0.110, 0.108), (0.190, 0.122, 0.100), (0.240, 0.150, 0.086), (0.300, 0.183, 0.069), (0.380, 0.212, 0.054), (0.470, 0.229, 0.043), (0.560, 0.232, 0.034),
           (0.650, 0.225, 0.027), (0.740, 0.208, 0.021), (0.820, 0.184, 0.016), (0.890, 0.152, 0.012), (0.940, 0.118, 0.009), (0.972, 0.082, 0.0065), (0.990, 0.048, 0.004), (1.0, 0.008, 0.0015)]
    rings = []
    for q, c, t in tab:
        r = q * R
        beta = math.atan2(pitch, 2 * math.pi * max(r, 0.30))
        ring = []
        for k in range(20):
            a = 2 * math.pi * k / 20
            u = math.cos(a)
            cx, ty = 0.5 * c * u, 0.5 * t * math.sin(a) * (0.72 + 0.28 * u if q > 0.2 else 1.0)
            ring.append((cx * math.cos(beta) - ty * math.sin(beta), cx * math.sin(beta) + ty * math.cos(beta), r))
        rings.append(ring)
    # the faces towards the pilot are painted black against glare
    blade = mk.loft(rings, None, cap_start=True, cap_end=True, ring_mats=lambda i, j: "Mat_Prop_Metal" if j < 10 else "Mat_Prop_Black")
    blade.smooth_angle = 60.0
    blades = [blade.copy().rotate((0, 1, 0), 120.0 * k) for k in range(3)]
    s_tip, s_base, r_base = P.SPINNER
    n = 14
    ln = s_base - s_tip
    prof = [(r_base * 0.90, P.PROP_S - s_base - 0.004), (r_base, P.PROP_S - s_base)]
    for k in range(1, n + 1):  # tangent ogive with a small round nose [plan]
        u = k / n
        u = 1 - (1 - u) ** 1.5
        prof.append((max(r_base * math.sqrt(max(1 - u ** 1.75, 0.0)) * (1 - 0.10 * u), 1e-4), P.PROP_S - s_base + ln * u))
    spin_m = mk.lathe(prof, (0, 0, 0), (0, 1, 0), 40, "Mat_Prop_Metal")
    spin_m.smooth_angle = 50.0
    hub = [spin_m]
    for d in dirs(3):  # root cuffs of the blades
        hub.append(mk.tube(mk.vmul(d, 0.15), mk.vmul(d, 0.292), 0.066, 18, "Mat_Steel_Dark", 0.062))
    base = merge([*blades, *hub])
    base.smooth_angle = 45.0
    spin = {"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin", "positive": "cw_from_pilot"}}
    e = G.MUST["exhaust_end"]
    for i, sx in ((1, -1.0), (2, 1.0)):
        o = (sx * NX, -P.PROP_S, TZ)
        G.pivot(f"Prop_{i}", "Exterior", o, base.copy().translate(o), extras=spin)  # both turn the same way: not mirrored
        dsc = mk.disc(o, (0, 1, 0), R, 48, "Mat_Prop_Disc")
        dsc.add(mk.disc(o, (0, -1, 0), R, 48, "Mat_Prop_Disc"))
        G.node(f"Prop_{i}_Disc", f"Prop_{i}", "mesh", origin=o, mesh=dsc, hidden=True, lod=False, keep_normals=True)
        G.point(f"Pt_Thrust_{i}", o)
        G.point(f"Pt_Exhaust_{i}", (sx * e[0], e[1], e[2]))


# ----------------------------------------------------------------------------------------------
# Undercarriage
# ----------------------------------------------------------------------------------------------
def _wheel(c, r, w, out):
    """Tyre 775 x 240 on a disc wheel; out = side of the hub cap."""
    h = w / 2
    half = [(0.565 * r, 0.70 * h), (0.60 * r, 0.88 * h), (0.70 * r, 0.985 * h), (0.80 * r, 0.96 * h), (0.89 * r, 0.80 * h), (0.95 * r, 0.56 * h), (0.985 * r, 0.30 * h)]
    tyre = mk.lathe([(a, -b) for a, b in half] + [(r, 0.0)] + half[::-1], c, (1, 0, 0), 44, "Mat_Rubber")
    k = out
    rim = mk.lathe([(0.10 * r, 0.50 * h * k), (0.30 * r, 0.50 * h * k), (0.46 * r, 0.62 * h * k), (0.52 * r, 0.74 * h * k), (0.60 * r, 0.80 * h * k), (0.60 * r, -0.80 * h * k),
                    (0.50 * r, -0.66 * h * k), (0.46 * r, -0.40 * h * k), (0.10 * r, -0.40 * h * k)], c, (1, 0, 0), 36, "Mat_Alu")
    parts = [tyre, rim, mk.tube(mk.vadd(c, (0.48 * h * k, 0, 0)), mk.vadd(c, (0.74 * h * k, 0, 0)), 0.115 * r, 18, "Mat_Steel_Dark", 0.09 * r),
             mk.tube(mk.vadd(c, (-0.42 * h * k, 0, 0)), mk.vadd(c, (-0.72 * h * k, 0, 0)), 0.40 * r, 24, "Mat_Steel_Dark")]  # brake drum
    for j in range(4):  # the holes of the wheel disc [plan]
        a = 2 * math.pi * (j + 0.5) / 4
        parts.append(mk.disc(mk.vadd(c, (0.565 * h * k, 0.36 * r * math.cos(a), 0.36 * r * math.sin(a))), (k, 0.0, 0.0), 0.05 * r, 12, "Mat_Black"))
    m = merge(parts)
    m.smooth_angle = 40.0
    return m


def _leg_control(deg):
    return G.control("X", deg, 0.0, "gear_retraction", "leg_down", retracted_deg=deg)


def _gear_point(name, p, r, stroke):
    G.point(name, p, extras={"gear": {"radius_m": r, "strut_travel_m": stroke, "spring_axis": "+Y"}})


def _slide(stroke):
    return G.control("Y", 0.0, stroke, "oleo", "compressed", "m")


def build_gear():
    r, w, dx = P.WHEEL_R, P.WHEEL_W, P.WHEEL_DX
    gx = P.GEAR_X
    hp = (gx, -P.MAIN_PIVOT[0], P.MAIN_PIVOT[1])
    foot = (gx, -P.MAIN_AXLE[0], P.MAIN_AXLE[1])
    d = mk.vnorm(mk.vsub(foot, hp))
    ln = mk.vlen(mk.vsub(foot, hp))
    at = lambda t: mk.vadd(hp, mk.vmul(d, t * ln))
    fwd = mk.vnorm(mk.vcross((1, 0, 0), d))
    fwd = fwd if fwd[1] > 0 else mk.vmul(fwd, -1.0)
    aft = mk.vmul(fwd, -1.0)
    # one oleo leg on a triangle of tubes, twin wheels on a common axle below it [plan front, side and rear views]
    parts = [mk.tube(at(0.10), at(0.60), 0.060, 20, "Mat_Alu"), mk.tube(at(0.575), at(0.635), 0.070, 20, "Mat_Steel_Dark"), mk.tube(at(0.20), at(0.26), 0.072, 20, "Mat_Steel_Dark"),
             mk.tube((gx - 0.27, hp[1], hp[2]), (gx + 0.27, hp[1], hp[2]), 0.040, 16, "Mat_Steel_Dark")]
    for k in (-1.0, 1.0):
        top = (gx + k * 0.22, hp[1], hp[2])
        parts.append(mk.tube(top, mk.vadd(at(0.24), (k * 0.045, 0, 0)), 0.030, 12, "Mat_Alu"))
        parts.append(mk.tube(mk.vadd(at(0.24), (k * 0.055, 0, 0)), mk.vadd(top, (0, -0.30, 0.03)), 0.019, 10, "Mat_Steel"))  # drag struts with the jack between them
    parts.append(mk.tube(mk.vadd(at(0.235), mk.vmul(aft, 0.05)), mk.vadd(hp, (0, -0.36, 0.02)), 0.028, 12, "Mat_Chrome"))
    parts.append(mk.polytube([mk.vadd(at(0.06), mk.vmul(fwd, 0.080)), mk.vadd(at(0.35), mk.vmul(fwd, 0.095)), mk.vadd(at(0.60), mk.vmul(fwd, 0.085)), mk.vadd(at(0.78), mk.vmul(fwd, 0.13)),
                              mk.vadd(at(0.93), mk.vmul(fwd, 0.075))], 0.008, 6, "Mat_Black"))
    leg = merge(parts)
    leg.smooth_angle = 35.0
    knee = mk.vadd(at(0.765), mk.vmul(aft, 0.175))
    a, b = mk.vadd(at(0.615), mk.vmul(aft, 0.060)), mk.vadd(at(0.925), mk.vmul(aft, 0.055))
    low = [mk.tube(at(0.45), at(0.985), 0.044, 20, "Mat_Chrome"), mk.tube(at(0.90), at(1.03), 0.064, 18, "Mat_Alu"),
           mk.tube((gx - dx - 0.02, foot[1], foot[2]), (gx + dx + 0.02, foot[1], foot[2]), 0.036, 16, "Mat_Steel"),
           mk.tube((gx - 0.075, foot[1], foot[2]), (gx + 0.075, foot[1], foot[2]), 0.062, 16, "Mat_Alu"),
           mk.obox(a, knee, 0.060, 0.020, "Mat_Alu", up=aft), mk.obox(knee, b, 0.060, 0.020, "Mat_Alu", up=aft), mk.tube(mk.vadd(knee, (-0.045, 0, 0)), mk.vadd(knee, (0.045, 0, 0)), 0.013, 8, "Mat_Steel")]
    oleo = merge(low)
    oleo.smooth_angle = 35.0
    wheels = merge([_wheel(mk.vadd(foot, (-dx, 0, 0)), r, w, -1.0), _wheel(mk.vadd(foot, (dx, 0, 0)), r, w, 1.0)])
    wheels.smooth_angle = 40.0

    def main(side, sx):
        flip = lambda p: (sx * p[0], p[1], p[2])
        G.pivot(f"Gear_Main_{side}", "Exterior", flip(hp), G.sided(leg, sx), extras=_leg_control(MAIN_RETRACT))
        # the file's local Y of the oleo runs up the leg: positive travel compresses it
        up = mk.vmul(d, -1.0)
        frame = ((1.0, 0.0, 0.0), mk.vcross(up, (1.0, 0.0, 0.0)), up)
        G.pivot(f"Gear_Oleo_Main_{side}", f"Gear_Main_{side}", flip(foot), G.sided(oleo, sx), hinge_axes=frame, extras=_slide(P.STROKE_MAIN))
        G.pivot(f"Wheel_Main_{side}", f"Gear_Oleo_Main_{side}", flip(foot), G.sided(wheels, sx), hinge_axes=G.IDENT, extras=G.SPIN)
        _gear_point(f"Pt_Gear_Contact_Main_{side}", (sx * foot[0], foot[1], foot[2] - r), r, P.STROKE_MAIN)
    G.both(main)
    _tail_skid()


def _tail_skid():
    """Sprung skid under the rear fuselage with a small roller behind its shoe for moving the aircraft by hand [plan]."""
    sp, zp = P.SKID_PIVOT
    ss, zs = P.SKID_SHOE
    top = (0.0, -sp, zp)
    shoe = (0.0, -ss, zs)
    parts = [mk.sphere(top, 0.045, 12, 8, "Mat_Steel_Dark")]
    for k in (-1.0, 1.0):
        x = k * 0.050
        parts += [mk.obox((x, -sp, zp), (x, -(ss - 0.02), zs + 0.09), 0.014, 0.085, "Mat_Steel", up=(0, 1, 0)),
                  mk.obox((x, -(ss + 0.02), zs + 0.10), (x, -P.st(11.80), zs + 0.10), 0.012, 0.045, "Mat_Steel")]
    parts.append(mk.tube((0.0, -(ss + 0.02), zs + 0.10), (0.0, -P.st(11.62), P.la(-0.32)), 0.034, 14, "Mat_Alu"))  # the shock absorber
    parts.append(mk.tube((0.0, -(ss - 0.01), zs + 0.24), (0.0, -P.st(11.615), P.la(-0.34)), 0.044, 14, "Mat_Steel_Dark"))
    curve = [(-0.235, 0.175), (-0.20, 0.10), (-0.13, 0.035), (-0.05, 0.004), (0.02, 0.0), (0.09, 0.014), (0.14, 0.040)]  # aft of the shoe's middle, up
    pts = [(0.0, -(ss + a), zs + b + 0.008) for a, b in curve]
    nrm = []
    for i in range(len(pts)):
        t = mk.vsub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)])
        nrm.append(mk.vnorm((0.0, -t[2], t[1])))
    nrm = [n if n[2] > 0 else mk.vmul(n, -1.0) for n in nrm]
    parts.append(G.ribbon([mk.vsub(p, mk.vmul(n, 0.008)) for p, n in zip(pts, nrm)], nrm, 0.150, 0.016, "Mat_Steel"))
    c = (0.0, -P.st(11.84), zs + 0.155)  # just clear of the ground when parked
    rr = P.la(0.09)
    parts += [mk.lathe([(0.45 * rr, -0.026), (0.85 * rr, -0.028), (rr, -0.012), (rr, 0.012), (0.85 * rr, 0.028), (0.45 * rr, 0.026)], c, (1, 0, 0), 22, "Mat_Rubber"),
              mk.tube(mk.vadd(c, (-0.024, 0, 0)), mk.vadd(c, (0.024, 0, 0)), 0.55 * rr, 16, "Mat_Alu"), mk.tube(mk.vadd(c, (-0.062, 0, 0)), mk.vadd(c, (0.062, 0, 0)), 0.010, 8, "Mat_Steel")]
    skid = merge(parts)
    skid.smooth_angle = 35.0
    up = (0.0, 0.0, 1.0)
    G.pivot("Tail_Skid", "Exterior", top, skid, hinge_axes=((1.0, 0.0, 0.0), mk.vcross(up, (1.0, 0.0, 0.0)), up), extras=_slide(P.STROKE_TAIL))
    _gear_point("Pt_Gear_Contact_Tail", (0.0, -ss, zs), 0.0, P.STROKE_TAIL)
