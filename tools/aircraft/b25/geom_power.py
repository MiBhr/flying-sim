"""Nacelles, engines, propellers and undercarriage of the B-25J (b25). Same frame as geom.py."""

import math

import geom as G
import plan_data as P
from lib import meshkit as mk
from lib.meshkit import lerp, merge

NX = P.NAC_X
C0, C1, C2 = P.COWL
CR = P.COWL_R
OPENING_R = 0.545  # [photo] 0.72 of the cowling
LEG_BAY, WHEEL_BAY = (6.02, 6.88), (6.90, 8.48)  # stations of the two doors [photo; sizes from the swing of the leg]
BAY_HW = 0.305
MAIN_RETRACT, NOSE_RETRACT = -87.5, -106.0
_HW, _ZT, _ZB = (G.curve([(r[0], r[k]) for r in P.NAC]) for k in (1, 2, 3))


def nac_ring(s, n=40):
    """Superellipse whose exponent grows a little towards the wheel bay; starts at the top."""
    w, zt, zb = max(_HW(s), 1e-4), _ZT(s), _ZB(s)
    zc, h = (zt + zb) / 2, max((zt - zb) / 2, 1e-4)
    e = 2.0 / lerp(2.0, 2.3, min(max((s - 4.9) / 1.5, 0.0), 1.0))
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, q = -math.sin(a), math.cos(a)  # wound outwards for geom.cut
        out.append((NX + w * math.copysign(abs(c) ** e, c), -s, zc + h * math.copysign(abs(q) ** e, q)))
    return out


def nac_bottom(s, x):
    w, zt, zb = _HW(s), _ZT(s), _ZB(s)
    e = lerp(2.0, 2.3, min(max((s - 4.9) / 1.5, 0.0), 1.0))
    u = min(abs(x - NX) / w, 1.0)
    return (zt + zb) / 2 - (zt - zb) / 2 * (1 - u ** e) ** (1 / e)


def nac_x(s, z):
    """Outer side of the nacelle at height z."""
    w, zt, zb = _HW(s), _ZT(s), _ZB(s)
    e = lerp(2.0, 2.3, min(max((s - 4.9) / 1.5, 0.0), 1.0))
    u = min(abs(z - (zt + zb) / 2) / ((zt - zb) / 2), 1.0)
    return NX + w * (1 - u ** e) ** (1 / e)


def dirs(n, phase=0.0):
    return [(math.sin(a), 0.0, math.cos(a)) for a in (2 * math.pi * (k + phase) / n for k in range(n))]


def build_power():
    _nacelle()
    _cowl()
    _engine()
    _propellers()


def _nacelle():
    sts = [4.72, 4.80, 4.90] + G.stations(4.9, 9.0, 0.17)[1:] + [9.08, 9.15, 9.22, 9.28, 9.33, 9.36, 9.378, 9.386]
    rings = [nac_ring(s) for s in sts]
    for i, k in ((0, 0.90), (1, 0.955)):  # goes in under the cowl flaps
        c = (NX, -sts[i], 0.0)
        rings[i] = [mk.vlerp(c, (p[0], -sts[i], p[2]), k) for p in rings[i]]
    m = mk.weld(mk.loft(rings, "Mat_Skin"), 1e-6)
    m.fm = ["Mat_Skin"] * len(m.f)
    low = lambda c, n: c[2] < -0.35 and n[2] < 0.2
    for tag, (a, b) in (("leg", LEG_BAY), ("wheel", WHEEL_BAY)):
        G.cut(m, G.prism([(NX - BAY_HW, a), (NX + BAY_HW, a), (NX + BAY_HW, b), (NX - BAY_HW, b)], "z"), tag, low)
    leg, m = G.take(m, "leg")
    wheel, m = G.take(m, "wheel")
    shell = [("solidify", 0.005, "Mat_Interior")]
    m.smooth_angle = 40.0
    G.both(lambda side, sx: G.static(f"Nacelle_{side}", "Exterior", G.sided(m, sx), mods=shell))

    def door(name, part, bay, hinge_out, open_deg):
        """Door hinged along its outboard or inboard edge."""
        part.set_mat("Mat_Skin")
        part.smooth_angle = 40.0
        k = 1.0 if hinge_out else -1.0
        x = NX + k * BAY_HW
        a, b = ((x, -s, nac_bottom(s, x)) for s in bay)

        def make(side, sx):
            pa, pb = ((sx * p[0], p[1], p[2]) for p in (a, b))
            G.pivot(f"{name}_{side}", "Exterior", pa, G.sided(part, sx), mods=shell,
                    hinge_axes=G.door_frame(mk.vsub(pb, pa), (-k * sx, 0.0, 0.0)),
                    extras=G.control("X", 0.0, open_deg, "door", "open"))
        G.both(make)
    door("Gear_Door_Leg", leg, LEG_BAY, False, 92.0)
    door("Gear_Door_Wheel", wheel, WHEEL_BAY, True, 100.0)

    # carburettor air scoop on the cowling [photo]: rounded box with an open mouth, faired into the nacelle
    def scoop(s, w, z0, z1, k=1.0, d=0.0):
        out = []
        for j in range(24):
            a = 2 * math.pi * j / 24
            c, q = math.cos(a), math.sin(a)
            out.append((NX + k * w * math.copysign(abs(c) ** 0.5, c), -s - d, (z0 + z1) / 2 + k * (z1 - z0) / 2 * math.copysign(abs(q) ** 0.5, q)))
        return out
    prof = [(4.40, 0.150, 0.700, 0.935), (4.42, 0.166, 0.688, 0.950), (4.52, 0.172, 0.68, 0.958), (4.85, 0.172, 0.66, 0.955),
            (5.10, 0.165, 0.62, 0.940), (5.40, 0.140, 0.58, 0.900), (5.70, 0.095, 0.56, 0.855), (5.85, 0.05, 0.56, 0.830)]
    rings = [scoop(4.62, 0.118, 0.735, 0.905), scoop(4.43, 0.126, 0.728, 0.912)] + [scoop(*p) for p in prof]
    sc = mk.loft(rings, None, cap_end=True, ring_mats=lambda i, j: "Mat_Black" if i == 0 else "Mat_Skin")
    sc.smooth_angle = 50.0
    end = mk.Mesh("Mat_Black")
    end.v = rings[0]
    end.face(range(24))
    # flat steel ring round the exhaust and the stub behind the cowl flaps, outboard [photo]
    s = 5.18
    z = 0.10
    x = nac_x(s, z)
    c = (x, -s, z)
    d = mk.vnorm((0.80, -0.60, -0.02))
    p0, p1 = mk.vadd(c, mk.vmul(d, -0.10)), mk.vadd(c, mk.vmul(d, 0.17))
    pipe = merge([mk.tube(p0, p1, 0.082, 20, "Mat_Exhaust", caps=False), mk.tube(p1, p0, 0.074, 20, "Mat_Exhaust", caps=False),
                  mk.disc(mk.vadd(p0, mk.vmul(d, 0.12)), d, 0.075, 20, "Mat_Black", up=(0, 0, 1)),
                  mk.torus(p1, d, 0.078, 0.007, 20, 8, "Mat_Exhaust"),
                  mk.lathe([(0.12, -0.012), (0.12, 0.008), (0.085, 0.022)], c, (1.0, -0.05, 0.05), 20, "Mat_Steel_Dark")])
    pipe.smooth_angle = 45.0
    G.MUST["exhaust_end"] = p1
    G.both(lambda side, sx: (G.static(f"Carb_Scoop_{side}", "Exterior", G.sided(merge([sc, end]), sx)),
                             G.static(f"Exhaust_{side}", "Exterior", G.sided(pipe, sx))))


def _cowl():
    pts = [(OPENING_R + 0.035, C0 + 0.17), (OPENING_R + 0.008, C0 + 0.11)]
    for k in range(11):  # the rounded lip
        a = math.pi * k / 10
        r = (OPENING_R + 0.655) / 2 - (0.655 - OPENING_R) / 2 * math.cos(a)
        pts.append((r, C0 + 0.075 * (1 - math.sin(a)) ** 1.0 * (0.9 if k < 5 else 1.0)))
    pts += [(0.692, C0 + 0.115), (0.722, C0 + 0.18), (0.742, C0 + 0.27), (0.752, C0 + 0.38), (CR, C0 + 0.50), (CR, C1 - 0.15), (0.752, C1)]
    m = mk.lathe([(r, -s) for r, s in pts], (NX, 0.0, 0.0), (0, 1, 0), 56, "Mat_Skin")
    m.f = m.f[:-2]  # lathe closes both ends: they stay open
    m.fm, m.fuv = m.fm[:-2], m.fuv[:-2]
    m.smooth_angle = 40.0
    shell = [("solidify", 0.006, "Mat_Steel_Dark")]
    G.both(lambda side, sx: G.static(f"Cowl_{side}", "Exterior", G.sided(m, sx), mods=shell))
    # cowl flaps in one node: closed at rest, opened by sliding is not modelled; a slight gap shows [photo]
    fl = []
    n = 18
    for k in range(n):
        a0, a1 = (2 * math.pi * (k + e) / n for e in (0.02, 0.98))
        if abs(math.remainder((a0 + a1) / 2, 2 * math.pi)) < 0.36:
            continue  # under the scoop
        rows = []
        for s, r in ((C1 + 0.006, 0.752), (C1 + 0.13, 0.757), (C2, 0.772)):
            rows.append([(NX + r * math.sin(lerp(a0, a1, t)), -s, r * math.cos(lerp(a0, a1, t))) for t in (0, 0.25, 0.5, 0.75, 1)])
        f = mk.loft(rows, "Mat_Skin", closed=False)
        fl.append(f)
    fm = merge(fl)
    fm.smooth_angle = 40.0
    # open strips give Blender no inside to find: turn every face away from the axis of the nacelle here
    for i, f in enumerate(fm.f):
        c = [sum(fm.v[k][a] for k in f) / len(f) for a in range(3)]
        n = mk.vcross(mk.vsub(fm.v[f[1]], fm.v[f[0]]), mk.vsub(fm.v[f[2]], fm.v[f[0]]))
        if n[0] * (c[0] - NX) + n[2] * c[2] < 0.0:
            fm.f[i] = tuple(reversed(f))
    G.both(lambda side, sx: G.static(f"Cowl_Flaps_{side}", "Exterior", G.sided(fm, sx), keep_normals=True, mods=[("solidify", 0.004, "Mat_Steel_Dark")]))


def _engine():
    """Wright R-2600: two rows of seven cylinders, reduction gear housing, ignition ring [photo B25j]."""
    ax = lambda s, r=0.0, d=(0, 0, 1): (NX + r * d[0], -s, r * d[2])
    parts = [mk.lathe([(0.10, 3.80), (0.165, 3.82), (0.175, 3.88), (0.215, 3.91), (0.25, 3.97), (0.27, 4.05), (0.285, 4.12), (0.30, 4.55), (0.34, 4.70)],
                      (NX, 0, 0), (0, -1, 0), 32, "Mat_Engine_Grey")]
    parts.append(mk.lathe([(0.23, 3.900), (0.23, 3.925)], (NX, 0, 0), (0, -1, 0), 32, "Mat_Engine_Black"))
    for d in dirs(18, 0.5):
        parts.append(mk.tube(ax(3.885, 0.205, d), ax(3.91, 0.205, d), 0.012, 6, "Mat_Steel"))
    parts.append(mk.torus((NX, -3.955, 0), (0, 1, 0), 0.325, 0.017, 42, 8, "Mat_Steel"))  # ignition harness
    for row, s in ((0, 4.14), (1, 4.42)):
        for d in dirs(7, 0.5 * row):
            parts.append(mk.tube(ax(s, 0.27, d), ax(s, 0.55, d), 0.078, 12, "Mat_Engine_Black"))
            for f in range(7):
                r = 0.337 + 0.035 * f
                parts.append(mk.tube(ax(s, r, d), ax(s, r + 0.010, d), 0.108, 12, "Mat_Engine_Black"))
            parts.append(mk.tube(ax(s, 0.57, d), ax(s, 0.66, d), 0.105, 14, "Mat_Engine_Black", 0.075))
            side = (d[2], 0.0, -d[0])
            for e in (-1, 1):  # rocker boxes and push rods
                h = mk.vadd(ax(s - 0.05, 0.63, d), mk.vmul(side, 0.055 * e))
                parts.append(mk.sphere(h, 0.032, 8, 6, "Mat_Engine_Black", (1, 1.6, 1)))
                if row == 0:
                    b = mk.vadd(ax(4.03, 0.27, d), mk.vmul(side, 0.035 * e))
                    parts.append(mk.tube(b, mk.vadd(h, (0, 0.02, 0)), 0.010, 6, "Mat_Steel_Dark"))
            parts.append(mk.polytube([ax(3.955, 0.325, d), ax(4.0, 0.44, d), ax(s - 0.09, 0.56, d)], 0.007, 5, "Mat_Steel_Dark"))
    parts.append(mk.torus((NX, -4.62, 0), (0, 1, 0), 0.56, 0.055, 36, 8, "Mat_Exhaust"))
    eng = merge(parts)
    eng.smooth_angle = 40.0
    mount = [mk.tube(ax(4.66, 0.32, d), ax(4.95, 0.52, e), 0.018, 6, "Mat_Steel") for d, e in zip(dirs(8, 0.5), dirs(8))]
    mount.append(mk.lathe([(1e-3, 4.955), (0.68, 4.955), (0.68, 4.965), (1e-3, 4.965)], (NX, 0, 0), (0, -1, 0), 28, "Mat_Steel_Dark"))
    baffle = mk.lathe([(0.67, 4.29), (0.745, 4.30)], (NX, 0, 0), (0, -1, 0), 40, "Mat_Engine_Black")
    baffle.f, baffle.fm, baffle.fuv = baffle.f[:-2], baffle.fm[:-2], baffle.fuv[:-2]
    mm = merge([*mount, baffle])
    tank = mk.tube((NX, -5.05, 0.30), (NX, -5.55, 0.30), 0.26, 18, "Mat_Interior")  # place assumed

    def make(side, sx):
        G.static(f"Engine_{side}", "Engine_Bay", G.sided(eng, sx))
        G.static(f"Engine_Mount_{side}", "Engine_Bay", G.sided(mm, sx))
        G.static(f"Oil_Tank_{side}", "Engine_Bay", G.sided(tank, sx))
    G.both(make)


def _propellers():
    """Hamilton Standard Hydromatic, three blades, black with yellow tips and a polished hub [photo]."""
    R = P.PROP_D / 2
    pitch = 3.9
    st = [0.10, 0.14, 0.19, 0.25, 0.33, 0.43, 0.54, 0.65, 0.76, 0.86, 0.947, 0.948, 0.972, 0.988, 0.997, 1.0]
    chord = [0.13, 0.14, 0.18, 0.235, 0.285, 0.315, 0.318, 0.305, 0.283, 0.255, 0.215, 0.2148, 0.185, 0.14, 0.075, 0.012]
    thick = [0.13, 0.12, 0.10, 0.075, 0.055, 0.043, 0.034, 0.028, 0.022, 0.018, 0.013, 0.013, 0.011, 0.008, 0.005, 0.002]
    rings = []
    for s, c, t in zip(st, chord, thick):
        r = s * R
        beta = math.atan2(pitch, 2 * math.pi * max(r, 0.25))
        ring = []
        for k in range(20):
            a = 2 * math.pi * k / 20
            cx, ty = 0.5 * c * math.cos(a), 0.5 * t * math.sin(a) * (0.75 + 0.25 * math.cos(a))
            ring.append((cx * math.cos(beta) - ty * math.sin(beta), cx * math.sin(beta) + ty * math.cos(beta), r))
        rings.append(ring)
    blade = mk.loft(rings, None, cap_start=True, cap_end=True, ring_mats=lambda i, j: "Mat_Prop_Tip" if i >= 11 else "Mat_Prop_Black")
    blade.fm[-1] = "Mat_Prop_Tip"
    blade.smooth_angle = 60.0
    blades = [blade.copy().rotate((0, 1, 0), 120.0 * k) for k in range(3)]
    hub = [mk.lathe([(0.13, -0.10), (0.17, -0.09), (0.185, -0.02), (0.185, 0.05), (0.15, 0.085), (0.138, 0.095), (0.138, 0.17),
                     (0.128, 0.225), (0.100, 0.265), (0.055, 0.285), (0.03, 0.288), (0.03, 0.30), (1e-4, 0.30)], (0, 0, 0), (0, 1, 0), 32, "Mat_Chrome")]
    for d in dirs(3):
        hub.append(mk.tube(mk.vmul(d, 0.08), mk.vmul(d, 0.235), 0.098, 18, "Mat_Chrome", 0.085))
    for d in dirs(12, 0.5):
        hub.append(mk.tube(mk.vadd(mk.vmul(d, 0.160), (0, 0.06, 0)), mk.vadd(mk.vmul(d, 0.160), (0, 0.096, 0)), 0.011, 6, "Mat_Steel"))
    base = merge([*blades, *hub])
    base.smooth_angle = 45.0
    spin = {"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin", "positive": "cw_from_pilot"}}
    e = G.MUST["exhaust_end"]
    for i, sx in ((1, -1.0), (2, 1.0)):
        o = (sx * NX, -P.PROP_S, 0.0)
        G.pivot(f"Prop_{i}", "Exterior", o, base.copy().translate(o), extras=spin)  # both turn the same way: not mirrored
        dsc = mk.disc(o, (0, 1, 0), R, 48, "Mat_Prop_Disc")
        dsc.add(mk.disc(o, (0, -1, 0), R, 48, "Mat_Prop_Disc"))
        G.node(f"Prop_{i}_Disc", f"Prop_{i}", "mesh", origin=o, mesh=dsc, hidden=True, lod=False, keep_normals=True)
        G.point(f"Pt_Thrust_{i}", o)
        G.point(f"Pt_Exhaust_{i}", (sx * e[0], e[1], e[2]))


# ----------------------------------------------------------------------------------------------
# Undercarriage
# ----------------------------------------------------------------------------------------------
def _wheel(c, r, w, side):
    """Low-pressure tyre with circumferential grooves on a cast rim with cooling holes [photo]."""
    h = w / 2
    prof = [(0.60 * r, -0.80 * h), (0.66 * r, -0.93 * h), (0.78 * r, -1.0 * h), (0.89 * r, -0.90 * h), (0.955 * r, -0.70 * h), (0.982 * r, -0.50 * h)]
    for g in (-0.36, -0.12, 0.12, 0.36):
        prof += [(0.997 * r, (g - 0.10) * h), (0.985 * r, (g - 0.07) * h), (0.985 * r, (g + 0.07) * h), (0.997 * r, (g + 0.10) * h)]
    prof += [(q, -y) for q, y in reversed(prof[:6])]
    prof[len(prof) // 2 - 1] = (0.985 * r, prof[len(prof) // 2 - 1][1])
    prof[7] = (r, prof[7][1])
    prof[14] = (r, prof[14][1])
    tyre = mk.lathe(prof, c, (1, 0, 0), 40, "Mat_Rubber")
    rim = mk.lathe([(0.10 * r, 0.62 * h), (0.30 * r, 0.62 * h), (0.36 * r, 0.52 * h), (0.52 * r, 0.52 * h), (0.55 * r, 0.80 * h), (0.61 * r, 0.84 * h), (0.61 * r, -0.84 * h),
                    (0.55 * r, -0.80 * h), (0.50 * r, -0.45 * h), (0.10 * r, -0.45 * h)], c, (1, 0, 0), 32, "Mat_Alu")
    parts = [tyre, rim, mk.tube(mk.vadd(c, (0.60 * h, 0, 0)), mk.vadd(c, (0.95 * h, 0, 0)), 0.13 * r, 16, "Mat_Alu"),
             mk.tube(mk.vadd(c, (-1.05 * h, 0, 0)), mk.vadd(c, (0.6 * h, 0, 0)), 0.09 * r, 12, "Mat_Steel")]
    for k in range(12):
        a = 2 * math.pi * k / 12
        parts.append(mk.disc(mk.vadd(c, (0.523 * h, 0.44 * r * math.cos(a), 0.44 * r * math.sin(a))), (1, 0, 0), 0.055 * r, 10, "Mat_Black"))
    m = merge(parts)
    m.smooth_angle = 40.0
    return m if side > 0 else m


def _scissors(top, bottom, d, w):
    """Torque links between two points of a leg, their knee along d."""
    knee = mk.vadd(mk.vlerp(top, bottom, 0.5), mk.vmul(d, 0.17))
    a = mk.vadd(top, mk.vmul(d, 0.055))
    b = mk.vadd(bottom, mk.vmul(d, 0.045))
    return [mk.obox(a, knee, w, 0.022, "Mat_Alu", up=d), mk.obox(knee, b, w, 0.022, "Mat_Alu", up=d),
            mk.tube(mk.vadd(knee, (-w * 0.6, 0, 0)), mk.vadd(knee, (w * 0.6, 0, 0)), 0.014, 8, "Mat_Steel")]


def _leg_control(deg):
    return G.control("X", deg, 0.0, "gear_retraction", "leg_forward", retracted_deg=deg)


def _gear_point(name, axle, r, stroke):
    G.point(name, (axle[0], axle[1], axle[2] - r), extras={"gear": {"radius_m": r, "strut_travel_m": stroke, "spring_axis": "+Y"}})


def build_gear():
    r, w = P.WHEEL_R_MAIN, P.WHEEL_W_MAIN
    hp = (P.MAIN_STRUT_X, -P.MAIN_PIVOT[0], P.MAIN_PIVOT[1])
    ax = (P.MAIN_AXLE_X, -P.MAIN_S, P.MAIN_AXLE_Z)
    foot = (P.MAIN_STRUT_X, ax[1], ax[2])
    d = mk.vnorm(mk.vsub(foot, hp))
    at = lambda t: mk.vadd(hp, mk.vmul(d, t))
    ln = mk.vlen(mk.vsub(foot, hp))
    fwd = mk.vnorm(mk.vcross((1, 0, 0), d))
    fwd = fwd if fwd[1] > 0 else mk.vmul(fwd, -1.0)
    leg = merge([mk.tube(hp, at(ln * 0.56), 0.070, 18, "Mat_Alu"), mk.tube(at(ln * 0.54), at(ln * 0.60), 0.078, 18, "Mat_Alu"),
                 mk.tube((hp[0] - 0.13, hp[1], hp[2]), (hp[0] + 0.40, hp[1], hp[2]), 0.05, 14, "Mat_Steel_Dark"),
                 mk.tube(at(ln * 0.40), (hp[0] + 0.34, hp[1], hp[2] - 0.02), 0.026, 10, "Mat_Steel"),
                 mk.tube(at(ln * 0.34), (hp[0], hp[1] - 0.50, hp[2] + 0.02), 0.030, 10, "Mat_Steel"),
                 mk.polytube([mk.vadd(at(0.05), mk.vmul(fwd, -0.085)), mk.vadd(at(ln * 0.5), mk.vmul(fwd, -0.085)), mk.vadd(at(ln * 0.8), mk.vmul(fwd, -0.10))], 0.009, 6, "Mat_Black")])
    leg.smooth_angle = 35.0
    oleo = merge([mk.tube(at(ln * 0.45), at(ln - 0.02), 0.052, 18, "Mat_Chrome"), mk.sphere(at(ln - 0.01), 0.085, 14, 10, "Mat_Alu"),
                  mk.tube((foot[0] - 0.06, foot[1], foot[2]), (ax[0] - 0.10, foot[1], foot[2]), 0.052, 14, "Mat_Alu"),
                  *_scissors(at(ln * 0.60), at(ln * 0.93), fwd, 0.07)])
    oleo.smooth_angle = 35.0
    slide = lambda stroke: G.control("Y", 0.0, stroke, "oleo", "compressed", "m")

    def main(side, sx):
        flip = lambda p: (sx * p[0], p[1], p[2])
        G.pivot(f"Gear_Main_{side}", "Exterior", flip(hp), G.sided(leg, sx), extras=_leg_control(MAIN_RETRACT))
        # the file's local Y of the oleo runs up the leg: positive travel compresses it
        frame = ((1.0, 0.0, 0.0), mk.vcross(mk.vmul(d, -1.0), (1.0, 0.0, 0.0)), mk.vmul(d, -1.0))
        G.pivot(f"Gear_Oleo_Main_{side}", f"Gear_Main_{side}", flip(foot), G.sided(oleo, sx), hinge_axes=frame, extras=slide(P.STROKE_MAIN))
        G.pivot(f"Wheel_Main_{side}", f"Gear_Oleo_Main_{side}", flip(ax), G.sided(_wheel(ax, r, w, 1), sx), hinge_axes=G.IDENT, extras=G.SPIN)
        _gear_point(f"Pt_Gear_Contact_Main_{side}", flip(ax), r, P.STROKE_MAIN)
    G.both(main)

    r, w = P.WHEEL_R_NOSE, P.WHEEL_W_NOSE
    hp = (0.0, -P.NOSE_PIVOT[0], P.NOSE_PIVOT[1])
    ax = (0.0, -P.NOSE_S, P.NOSE_AXLE_Z)
    knee = (0.0, hp[1], ax[2] + r + 0.10)  # the fork begins above the tyre
    leg = merge([mk.tube(hp, (0, hp[1], knee[2] + 0.24), 0.058, 16, "Mat_Alu"), mk.tube((-0.15, hp[1], hp[2]), (0.15, hp[1], hp[2]), 0.04, 12, "Mat_Steel_Dark"),
                 mk.tube((0, hp[1], knee[2] + 0.24), (0, hp[1], knee[2] + 0.31), 0.068, 16, "Mat_Alu"),
                 mk.tube((0.0, hp[1] - 0.05, hp[2] - 0.40), (0.0, hp[1] - 0.62, hp[2] - 0.02), 0.024, 10, "Mat_Steel"),
                 mk.tube((0.05, hp[1] + 0.06, hp[2] - 0.12), (0.05, hp[1] + 0.06, hp[2] - 0.48), 0.028, 10, "Mat_Black")])
    leg.smooth_angle = 35.0
    parts = [mk.tube((0, hp[1], knee[2] + 0.45), knee, 0.043, 16, "Mat_Chrome"), mk.sphere(knee, 0.075, 14, 8, "Mat_Alu", (1.3, 1, 0.8)),
             *_scissors((0, hp[1], knee[2] + 0.25), (0, hp[1], knee[2] + 0.02), (0, -1, 0), 0.055)]
    for sx in (-1.0, 1.0):  # fork
        q = sx * (w / 2 + 0.035)
        parts += [mk.obox((0, knee[1], knee[2] - 0.01), (q, knee[1], knee[2] - 0.03), 0.075, 0.05, "Mat_Alu"),
                  mk.obox((q, knee[1], knee[2] - 0.01), (q, ax[1], ax[2] - 0.03), 0.028, 0.07, "Mat_Alu", up=(0, 1, 0))]
    parts.append(mk.tube((-w / 2 - 0.055, ax[1], ax[2]), (w / 2 + 0.055, ax[1], ax[2]), 0.026, 12, "Mat_Steel"))
    fork = merge(parts)
    fork.smooth_angle = 35.0
    G.pivot("Gear_Nose", "Exterior", hp, leg, extras=_leg_control(NOSE_RETRACT))
    G.node("Gear_Oleo_Nose", "Gear_Nose", origin=knee, extras=slide(P.STROKE_NOSE))
    G.pivot("Nose_Steer", "Gear_Oleo_Nose", knee, fork, hinge_axes=((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
            extras=G.control("X", -P.NOSE_STEER_DEG, P.NOSE_STEER_DEG, "nose_steer", "left"))
    G.pivot("Wheel_Nose", "Nose_Steer", ax, _wheel(ax, r, w, 1), hinge_axes=G.IDENT, extras=G.SPIN)
    _gear_point("Pt_Gear_Contact_Nose", ax, r, P.STROKE_NOSE)
    # walls of the bay, so that the open door does not show the empty hull
    y0, y1 = 1.60, 3.27
    t = 0.004
    bay = merge([mk.box((x, -(y0 + y1) / 2, -0.44), (t, y1 - y0, 0.80), "Mat_Interior") for x in (-0.19, 0.24)]
                + [mk.box((0.025, -(y0 + y1) / 2, -0.045), (0.43, y1 - y0, t), "Mat_Interior"),
                   mk.box((0.025, -y1, -0.44), (0.43, t, 0.80), "Mat_Interior"), mk.box((0.025, -y0, -0.40), (0.43, t, 0.70), "Mat_Interior")])
    G.static("Gear_Bay_Nose", "Exterior", bay)
