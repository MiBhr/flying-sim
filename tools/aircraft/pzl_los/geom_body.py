"""Fuselage of the PZL.37B Łoś (pzl_los): skin, glazing, canopy, gunner's shield, ventral tub, guns, fittings.

The sections are two half ellipses of the same width, the wider part a little above the middle [plan, sections M-M
and N-N]; windows, doors and the gun pits are cut into the lofted skin along their outlines (geom.cut).
Same frame as geom.py.
"""

import math

import geom as G
import plan_data as P
from lib import meshkit as mk
from lib.meshkit import lerp, merge

_TOP, _BOT, _HW, _SPINE, _DECK = (G.curve([(r[0], r[1]) for r in t]) for t in (P.FUS_TOP, P.FUS_BOT, P.FUS_HW, P.FUS_SPINE, P.DECK))
S0, S1 = 0.0, P.FUS_TOP[-1][0]
PIT0 = P.PIT[0]
N_HALF = 30  # points of half a section


def _mid(s):
    """Height of the greatest width."""
    t, b = _SPINE(s), _BOT(s)
    return t - P.WIDEST * (t - b)


def _clip(s, z):
    """Behind the gunner's shield the back is cut down to a deck; its edge is rounded."""
    if not PIT0 + 5e-4 < s < P.st(8.95):
        return z
    d, k = _DECK(s), 0.030
    h = max(k - abs(z - d), 0.0) / k
    return min(z, d) - h * h * k / 4


def fus_zt(s):
    return _clip(s, _TOP(s))


def fus_zb(s):
    return _BOT(s)


def fus_x_at(s, z):
    """Half width of the skin at station s and height z (0 outside it)."""
    m = _mid(s)
    if z <= fus_zb(s) or z >= fus_zt(s):
        return 0.0
    h = _TOP(s) - m if z > m else m - _BOT(s)
    return _HW(s) * math.sqrt(max(1 - ((z - m) / h) ** 2, 0.0))


def top_z(s, x):
    u = min(abs(x) / _HW(s), 1.0)
    return _clip(s, _mid(s) + (_TOP(s) - _mid(s)) * math.sqrt(1 - u * u))


def bot_z(s, x):
    u = min(abs(x) / _HW(s), 1.0)
    return _mid(s) - (_mid(s) - _BOT(s)) * math.sqrt(1 - u * u)


def half_ring(s):
    """Starboard half of the section from the keel to the top."""
    m, w, zt, zb = _mid(s), _HW(s), _TOP(s), _BOT(s)
    out = []
    for k in range(N_HALF + 1):
        a = math.pi * (k / N_HALF - 0.5)
        c, q = math.cos(a), math.sin(a)
        c = 0.0 if k in (0, N_HALF) else c
        out.append((w * c, -s, _clip(s, m + (zt - m if q > 0 else m - zb) * q)))
    return out


def full_ring(s):
    r = half_ring(s)
    return r + [(-x, y, z) for x, y, z in reversed(r[1:-1])]


def skin_stations():
    st = [0.0, 0.006, 0.02, 0.035, 0.05, 0.075, 0.10, 0.14, 0.19, 0.25, 0.32, 0.40, 0.50, 0.63, 0.77, 0.94, 1.12, 1.30, 1.50, 1.68, 1.86, 2.05, 2.2, 2.29,
          2.34, 2.38, 2.42, 2.47, 2.52, 2.57, 2.62, 2.67, 2.70, 2.78, 2.95, 3.14, 3.35, 3.55, 3.64]
    st = [P.st(v) for v in st]
    st += G.stations(P.st(3.64), P.SHIELD[0], 0.32)[1:] + G.stations(P.SHIELD[0], PIT0 - 1e-3, 0.08)[1:]
    st += [PIT0 + 1e-3] + G.stations(PIT0 + 1e-3, P.PIT[1], 0.09)[1:] + G.stations(P.PIT[1], P.st(9.0), 0.13)[1:]
    st += G.stations(P.st(9.0), P.st(12.9), 0.27)[1:] + [P.st(v) for v in (13.0, 13.1, 13.17, 13.21, 13.232, 13.24)]
    return st


def side_pt(s, z, sx, off=0.0):
    """Point of the skin at (s, z) on one side, moved outwards by off, and its normal."""
    e = 0.004
    x = fus_x_at(s, z)
    dxs = (fus_x_at(s + e, z) - fus_x_at(max(s - e, 0), z)) / (2 * e)
    dxz = (fus_x_at(s, z + e) - fus_x_at(s, z - e)) / (2 * e)
    n = mk.vnorm((sx, max(-3.0, min(3.0, dxs)), -max(-9.0, min(9.0, dxz))))
    return mk.vadd((sx * x, -s, z), mk.vmul(n, off)), n


def ring_path(s, z0, z1=None):
    """Points and normals of the section at s above height z0, from port over the top to starboard."""
    r = [p for p in half_ring(s) if p[2] > z0 + 0.012]
    right = [side_pt(s, z0, 1.0)[0]] + r
    path = [(-x, y, z) for x, y, z in right[:-1]] + right[::-1]
    out = []
    for i, p in enumerate(path):
        t = mk.vsub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)])
        n = mk.vnorm((-t[2], 0.0, t[0]))
        out.append(n if mk.vdot(n, (p[0], 0.0, p[2] - z0 + 0.3)) > 0 else mk.vmul(n, -1.0))
    del z1
    return path, out


def _bar(path, normals, width, thick, mat):
    """Glazing bar: the outside strip on the pane, and the painted inside one that covers it from within."""
    d = 0.012
    back = G.ribbon([mk.vsub(p, mk.vmul(mk.vnorm(n), d)) for p, n in zip(path, normals)], normals, width, d, "Mat_Interior")
    return merge([G.ribbon(path, normals, width, thick, mat), back])


def bar_ring(s, z0, width=0.035, mat="Mat_Frame", thick=0.006):
    return _bar(*ring_path(s, z0), width, thick, mat)


def bar_low(s, z1, width=0.035, mat="Mat_Frame", thick=0.006):
    """Bar round the lower part of the section at s, below height z1."""
    r = [side_pt(s, z1, 1.0)[0]] + [p for p in half_ring(s)[::-1] if p[2] < z1 - 0.012]
    path = [(-x, y, z) for x, y, z in r[:-1]] + r[::-1]
    out = []
    for i in range(len(path)):
        t = mk.vsub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)])
        out.append(mk.vnorm((t[2], 0.0, -t[0])))
    return _bar(path, out, width, thick, mat)


def bar_side(pts, sx, width=0.03, mat="Mat_Frame", thick=0.006):
    """Bar on the side of the skin through (s, z) points."""
    path = []
    for (a, b), (c, d) in zip(pts, pts[1:]):
        n = max(2, int(abs(c - a) / 0.07), int(abs(d - b) / 0.06))
        path += [(lerp(a, c, k / n), lerp(b, d, k / n)) for k in range(n)]
    path.append(pts[-1])
    got = [side_pt(s, z, sx) for s, z in path]
    return _bar([g[0] for g in got], [g[1] for g in got], width, thick, mat)


def bar_long(f, s0, s1, sx, width=0.028, mat="Mat_Frame"):
    """Bar along the fuselage that keeps its place in the section: f = angle over the horizontal, degrees."""
    a = math.radians(f)
    n = max(4, int((s1 - s0) / 0.07))
    pts, nrm = [], []
    for k in range(n + 1):
        s = lerp(s0, s1, k / n)
        m, w = _mid(s), _HW(s)
        h = _TOP(s) - m if a > 0 else m - _BOT(s)
        p = (sx * w * math.cos(a), -s, m + h * math.sin(a))
        pts.append(p)
        nrm.append(mk.vnorm((sx * math.cos(a) / w, 0.9, math.sin(a) / h)) if s < 0.5 else mk.vnorm((sx * math.cos(a) / w, 0.2, math.sin(a) / h)))
    return _bar(pts, nrm, width, 0.006, mat)


def right(c, n):
    return c[0] > 0


def left(c, n):
    return c[0] < 0


SHELL = [("solidify", 0.005, "Mat_Interior")]


def finish(p, mat=None, angle=35.0):
    if mat:
        p.set_mat(mat)
    p.smooth_angle = angle
    return p


def build_fuselage():
    m = mk.weld(mk.loft([full_ring(s) for s in skin_stations()], "Mat_Skin", cap_start=True, cap_end=True), 1e-6)
    m.fm = ["Mat_Skin"] * len(m.f)
    pr = G.prism
    f0, f1, f2, f3 = P.NOSE_FRAMES
    tip = P.st(0.10)
    # the glazed nose: all round in front of the second frame, above the sill behind it; then its opening pane to port
    G.cut(m, pr([(tip, P.CHIN_Z), (f1, P.CHIN_Z), (f1, 1.2), (tip, 1.2)], "x"), "glass")
    G.cut(m, pr([(f1, 0.0), (f3, 0.0), (f3, 1.2), (f1, 1.2)], "x"), "glass", lambda c, n: True)
    G.cut(m, pr([(f1, 0.0), (f2, 0.0), (f2, P.la(0.28)), (f1, P.la(0.28))], "x"), "window", left)
    # windscreen and canopy
    w0, w1 = P.SCREEN
    c0, _, c2 = P.CANOPY
    z0, z1 = P.CANOPY_Z
    G.cut(m, pr([(w0, P.la(0.865)), (P.st(2.50), P.la(0.665)), (w1, P.la(0.665)), (w1, 1.4), (w0, 1.4)], "x"), "glass")
    G.cut(m, pr([(c0, z0), (c2, z0), (c2, 1.4), (c0, 1.4)], "x"), "canopy")
    # gunner's shield with its hollow rear edge, and the pit behind it
    h0, h1 = P.SHIELD
    zs = P.la(0.665)
    G.cut(m, pr([(h0, zs), (h1, zs), (h1, 1.4), (h0, 1.4)], "x"), "shield", lambda c, n: True)
    circle = [(P.st(7.32) + 0.20 * math.cos(math.pi * 2 * k / 24), P.la(0.86) + 0.20 * math.sin(math.pi * 2 * k / 24)) for k in range(24)]
    G.cut(m, pr([(a, b) for a, b in circle], "x"), "open", lambda c, n: c[2] > zs)
    G.cut(m, pr([(PIT0 - 2e-3, zs), (P.PIT[1], zs), (P.PIT[1], 1.3), (PIT0 - 2e-3, 1.3)], "x"), "open", lambda c, n: True)
    # underneath: the bomb bay of the fuselage in four leaves, the ventral gunner's opening
    low = lambda c, n: c[2] < -0.3 and n[2] < 0.1
    b0, b1 = P.BOMB_S
    hw = P.BODY_BAY_HW
    for tag, x0, x1 in (("bayRa", 0.0, hw / 2), ("bayRb", hw / 2, hw), ("bayLa", -hw / 2, 0.0), ("bayLb", -hw, -hw / 2)):
        G.cut(m, pr([(x0, b0), (x1, b0), (x1, b1), (x0, b1)], "z"), tag, low)
    t0, t1 = P.TUB
    G.cut(m, pr(G.rounded(-0.25, t0 + 0.10, 0.25, t1 - 0.08, 0.10), "z"), "open", low)

    glass, m = G.take(m, "glass")
    _, m = G.take(m, "open")
    parts = {}
    for t in ("window", "canopy", "shield", "bayRa", "bayRb", "bayLa", "bayLb"):
        parts[t], m = G.take(m, t)
    G.static("Fuselage", "Exterior", finish(m), mods=SHELL)
    G.static("Glazing", "Exterior", finish(glass, "Mat_Glass", 60.0))
    G.static("Shield_Dorsal", "Exterior", finish(parts["shield"], "Mat_Glass", 60.0))

    p, _ = side_pt(f1, P.la(0.14), -1.0)
    G.pivot("Window_Nose", "Exterior", p, finish(parts["window"], "Mat_Glass", 60.0), extras=G.control("Z", 0.0, 0.46, "sliding_window", "aft_open", "m"))
    a, b = (side_pt(s, z0, -1.0)[0] for s in (c0, c2))
    cp = finish(parts["canopy"], "Mat_Glass", 60.0)
    cp.fm = ["Mat_Glass_Tint" if G.face_info(cp, i)[0][2] > z1 else "Mat_Glass" for i in range(len(cp.f))]
    G.pivot("Canopy", "Exterior", a, cp, hinge_axes=G.hinge_frame(mk.vsub(a, b), (1.0, 0.0, 0.4)),
            extras=G.control("X", 0.0, 95.0, "canopy", "opens_to_port"))
    names = []

    def bay(side, sx):
        for key, hx, tx in (("0a", 0.0, 1.0), ("0b", hw, -1.0)):
            ha, hb = ((sx * hx, -s, bot_z(s, hx)) for s in (b0, b1))
            G.pivot(f"Bomb_Door_{side}_{key}", "Exterior", ha, finish(parts[f"bay{side}{key[1]}"], "Mat_Skin"),
                    mods=[("solidify", 0.004, "Mat_Interior")], hinge_axes=G.door_frame(mk.vsub(hb, ha), (sx * tx, 0.0, 0.0)),
                    extras=G.control("X", 0.0, 85.0, "door", "open"))
            names.append(f"Bomb_Door_{side}_{key}")
    G.both(bay)
    G.MUST["body_bomb_doors"] = names
    _frames()
    _tub()
    _guns()
    _fittings()


def _frames():
    f0, f1, f2, f3 = P.NOSE_FRAMES
    tip = P.st(0.10)
    b = [bar_ring(f2, 0.0), bar_ring(f3, 0.0, 0.05), bar_ring(f1, 0.0), bar_low(f1, 0.0, 0.05), bar_ring(f0, 0.0, 0.03), bar_low(f0, 0.0, 0.03),
         bar_ring(tip + 0.006, 0.0, 0.03), bar_low(tip + 0.006, 0.0, 0.03)]
    for sx in (1.0, -1.0):
        b.append(bar_side([(tip, 0.0), (f1, 0.0), (f3, 0.0)], sx, 0.045))
        b.append(bar_long(33.0, tip, f3, sx))
        b.append(bar_long(63.0, tip, f3, sx))
        b.append(bar_long(-27.0, tip, f1, sx))
        b.append(bar_long(-52.0, tip, P.st(0.62), sx))
        b.append(bar_side([(f1, P.CHIN_Z), (P.st(0.5), P.la(-0.615))], sx, 0.03))
        b.append(bar_side([(f1, P.la(0.28)), (f2, P.la(0.28))], sx, 0.02) if sx < 0 else bar_side([(f1, P.la(0.285)), (f2, P.la(0.285))], sx, 0.02))
        b.append(bar_side([(P.st(1.03), 0.0), (P.st(1.03), P.la(0.28))], sx, 0.02))
    b.append(bar_long(90.0, tip, f3, 1.0))
    # windscreen: sill, two posts, the bow in front of the canopy
    w0, w1 = P.SCREEN
    sill = [(w0, P.la(0.865)), (P.st(2.50), P.la(0.665)), (w1, P.la(0.665))]
    for sx in (1.0, -1.0):
        b.append(bar_side(sill, sx, 0.03))
        b.append(bar_side([(P.st(2.50), P.la(0.665)), (P.st(2.615), P.la(1.04))], sx, 0.03))
        b.append(bar_long(66.0, w0 + 0.01, w1, sx, 0.026))
    b.append(bar_ring(w0 + 0.004, P.la(0.87), 0.028))
    b.append(bar_ring(w1, P.la(0.665), 0.05))
    # shield
    h0, _ = P.SHIELD
    b.append(bar_ring(h0, P.la(0.665), 0.05))
    zs, r = P.la(0.665), 0.20
    for sx in (1.0, -1.0):
        b.append(bar_side([(h0, zs), (P.st(7.28), zs)], sx, 0.04))
        edge = [(P.st(7.32) - r * math.cos(a), P.la(0.86) + r * math.sin(a)) for a in (math.radians(-70 + 14 * k) for k in range(10))]
        edge = [e for e in edge if zs < e[1] < fus_zt(min(e[0], PIT0 - 0.002)) - 0.02 and e[0] < PIT0 - 0.002]
        b.append(bar_side(edge, sx, 0.022))
    m = merge(b)
    m.smooth_angle = 30.0
    G.static("Glazing_Frames", "Exterior", m)

    c0, c1, c2 = P.CANOPY
    z0, z1 = P.CANOPY_Z
    k = [bar_ring(c0 + 0.016, z0, 0.032), bar_ring(c1, z0, 0.034), bar_ring(c2 - 0.016, z0, 0.032)]
    for sx in (1.0, -1.0):
        k.append(bar_side([(c0, z0 + 0.016), (c2, z0 + 0.016)], sx, 0.032))
        k.append(bar_side([(c0, z1), (c2, z1)], sx, 0.03))
    k.append(bar_long(90.0, c0, c2, 1.0, 0.03))
    c = merge(k)
    c.smooth_angle = 30.0
    G.child_mesh("Canopy_Frames", "Canopy", c)


def _tub():
    """Raised rim of the ventral gunner's opening [plan; photograph of the captured aircraft]."""
    t0, t1 = P.TUB
    rows = []
    n = 40
    for u, off in ((0.0, 0.0), (0.15, 0.030), (0.45, 0.050), (0.85, 0.052), (1.0, 0.040), (1.0, 0.002)):
        row = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, q = math.cos(a), math.sin(a)
            f = lambda v: math.copysign(abs(v) ** 0.62, v)
            ox, os_ = 0.345 * f(c), (t1 - t0) / 2 * f(q)
            ix, is_ = 0.25 * f(c), ((t1 - 0.08) - (t0 + 0.10)) / 2 * f(q)
            x = lerp(ox, ix, u)
            s = lerp((t0 + t1) / 2 + os_, (t0 + t1) / 2 + 0.01 + is_, u)
            row.append((x, -s, bot_z(s, x) - off))
        rows.append(row)
    m = mk.loft(rows, "Mat_Skin")
    m.smooth_angle = 50.0
    G.static("Tub_Ventral", "Exterior", m)


def wz37(muzzle_y, z=0.0):
    """PWU wz. 37 (7.92 mm) with its drum magazine; muzzle forwards on +Y, drawn round the origin [photo]."""
    y = muzzle_y
    parts = [mk.tube((0, y, z), (0, y - 0.60, z), 0.0085, 10, "Mat_Gun"), mk.tube((0, y, z), (0, y - 0.055, z), 0.014, 10, "Mat_Gun", 0.010),
             mk.tube((0, y - 0.30, z), (0, y - 0.60, z), 0.016, 12, "Mat_Gun"), mk.box((0, y - 0.78, z - 0.005), (0.045, 0.36, 0.070), "Mat_Gun"),
             mk.lathe([(0.03, 0.036), (0.135, 0.036), (0.14, 0.045), (0.14, 0.080), (0.13, 0.088), (0.03, 0.092)], (0, y - 0.73, z), (0, 0, 1), 28, "Mat_Steel_Dark"),
             mk.box((0, y - 0.97, z - 0.012), (0.030, 0.045, 0.055), "Mat_Gun"), mk.obox((0, y - 0.90, z - 0.035), (0, y - 0.95, z - 0.135), 0.022, 0.040, "Mat_Wood", up=(0, 1, 0)),
             mk.tube((-0.035, y - 0.985, z + 0.02), (0.035, y - 0.985, z + 0.02), 0.011, 8, "Mat_Wood")]
    for k in range(5):
        parts.append(mk.tube((0, y - 0.33 - 0.055 * k, z), (0, y - 0.345 - 0.055 * k, z), 0.0195, 12, "Mat_Gun"))
    # ring and bead sights
    parts += [mk.torus((0, y - 0.80, z + 0.165), (0, 1, 0), 0.042, 0.0022, 20, 6, "Mat_Gun"), mk.torus((0, y - 0.80, z + 0.165), (0, 1, 0), 0.018, 0.0016, 14, 6, "Mat_Gun"),
              mk.tube((0.024, y - 0.80, z + 0.03), (0.0, y - 0.80, z + 0.123), 0.003, 6, "Mat_Gun"), mk.tube((0, y - 0.10, z), (0, y - 0.10, z + 0.12), 0.0026, 6, "Mat_Gun"),
              mk.sphere((0, y - 0.10, z + 0.124), 0.006, 8, 6, "Mat_Gun")]
    m = merge(parts)
    m.smooth_angle = 35.0
    return m


def _guns():
    guns = []

    def gun(name, pivot, muzzle, turn, mount, lo, hi, **limits):
        """A gun drawn along +Y about its trunnion, turned by `turn` degrees about X into its rest place."""
        m = wz37(muzzle)
        m.rotate((1, 0, 0), turn).translate(pivot)
        node = mk.merge([m, *mount])
        node.smooth_angle = 35.0
        G.pivot(name, "Exterior", pivot, node, extras=G.control("X", lo, hi, "gun_elevation", "muzzle_up", **limits))
        guns.append(name)
    p = (0.0, -0.035, P.la(0.02))
    ball = [mk.sphere(p, 0.055, 16, 10, "Mat_Gun")]
    gun("Gun_Nose", p, 0.40, 0.0, ball, -45.0, 25.0, traverse_deg=[-25.0, 25.0])
    # slide in front: a slot from top to bottom in the metal nose piece, in which the mount moves [photo]
    slot = [mk.lathe([(0.075, -0.02), (0.075, 0.018), (0.050, 0.030)], p, (0, 1, 0), 20, "Mat_Steel_Dark")]
    for sx in (-1.0, 1.0):
        slot.append(mk.tube((sx * 0.052, -0.055, P.la(-0.20)), (sx * 0.052, -0.055, P.la(0.20)), 0.010, 8, "Mat_Steel"))
    G.static("Gun_Mount_Nose", "Exterior", merge(slot))

    q = (0.0, -P.st(7.74), P.la(0.84))
    arc = [mk.torus((0.0, -P.st(7.62), P.la(0.70)), (0, 0, 1), 0.235, 0.012, 40, 8, "Mat_Steel_Dark")]
    arc.append(mk.tube((0.0, -P.st(7.62), P.la(0.66)), (0.0, -P.st(7.62), P.la(0.72)), 0.03, 12, "Mat_Steel_Dark"))
    G.static("Gun_Mount_Dorsal", "Exterior", merge([*arc, mk.tube((0.0, q[1] + 0.02, P.la(0.70)), (0, q[1], q[2] - 0.03), 0.014, 8, "Mat_Steel")]))
    d = wz37(0.72)
    d.rotate((0, 0, 1), 180.0).rotate((1, 0, 0), -3.0).translate(q)
    dm = merge([d, mk.box((0, q[1], q[2] - 0.035), (0.05, 0.07, 0.03), "Mat_Steel_Dark")])
    dm.smooth_angle = 35.0
    G.pivot("Gun_Dorsal", "Exterior", q, dm, hinge_axes=((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0)),
            extras=G.control("X", -10.0, 60.0, "gun_elevation", "muzzle_up", traverse_deg=[-85.0, 85.0]))
    guns.append("Gun_Dorsal")

    s = P.st(9.05)
    v = (0.0, -s, fus_zb(s) + 0.05)
    g = wz37(0.70)
    g.rotate((0, 0, 1), 180.0).rotate((1, 0, 0), 22.0).translate(v)
    gm = merge([g, mk.tube((-0.24, v[1], v[2]), (0.24, v[1], v[2]), 0.012, 8, "Mat_Steel"), mk.box(v, (0.06, 0.08, 0.05), "Mat_Steel_Dark")])
    gm.smooth_angle = 35.0
    G.pivot("Gun_Ventral", "Exterior", v, gm, hinge_axes=((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0)),
            extras=G.control("X", -38.0, 22.0, "gun_elevation", "muzzle_up", traverse_deg=[-60.0, 60.0]))
    guns.append("Gun_Ventral")
    G.MUST["gun_nodes"] = guns


def _fittings():
    parts = []
    z = fus_zt(P.MAST_S) - 0.02
    top = (0.0, -P.MAST_S, P.MAST_TOP)
    parts.append(mk.strut((0.0, -P.MAST_S, z), top, 0.075, 0.030, 14, "Mat_Khaki"))
    arm = (0.0, -P.st(3.35), P.MAST_TOP - 0.015)  # the pitot head points forwards from the aerial mast [plan, photo]
    parts += [mk.tube((0.0, -P.MAST_S, arm[2]), mk.vadd(arm, (0, -0.10, 0)), 0.012, 10, "Mat_Steel_Dark"), mk.tube(mk.vadd(arm, (0, -0.10, 0)), arm, 0.008, 10, "Mat_Steel"),
              mk.tube(mk.vadd(arm, (0, -0.16, -0.02)), mk.vadd(arm, (0, -0.02, -0.02)), 0.006, 8, "Mat_Steel")]
    m = merge(parts)
    m.smooth_angle = 40.0
    G.static("Aerial_Mast", "Exterior", m)
    G.MUST["pitot"] = arm
    fin = (-P.FIN_X, -P.st(12.36), G.FIN_ZMAX)
    deck = (0.0, -P.st(8.05), fus_zt(P.st(8.05)))
    wire = merge([mk.tube(mk.vadd(top, (0, 0, -0.02)), fin, 0.0022, 5, "Mat_Steel_Dark"), mk.tube(fin, deck, 0.0022, 5, "Mat_Steel_Dark"),
                  mk.tube(mk.vadd(deck, (0, 0, -0.02)), mk.vadd(deck, (0, -0.01, 0.045)), 0.012, 8, "Mat_White")])
    G.static("Aerial_Wire", "Exterior", wire, lod=False)

    # landing light under the nose, flush behind its own pane, and the small port ahead of it [plan]
    s = P.st(1.29)
    c = (0.0, -s, fus_zb(s))
    down = mk.vnorm((0.0, (fus_zb(s + 0.05) - fus_zb(s - 0.05)) / 0.10, -1.0))
    r = P.la(0.155)
    lamp = [mk.disc(mk.vadd(c, mk.vmul(down, 0.004)), down, r * 0.86, 28, "Mat_Lamp_White", up=(0, 1, 0)),
            mk.lathe([(r, -0.01), (r * 1.04, 0.012), (r * 0.94, 0.016), (r * 0.86, 0.006)], c, down, 28, "Mat_Frame", hint=(0, 1, 0)),
            mk.lathe([(r * 0.90, 0.010), (r * 0.6, 0.026), (1e-4, 0.034)], c, down, 28, "Mat_Glass", hint=(0, 1, 0))]
    s = P.st(0.90)
    c2 = (0.0, -s, fus_zb(s))
    d2 = mk.vnorm((0.0, (fus_zb(s + 0.05) - fus_zb(s - 0.05)) / 0.10, -1.0))
    lamp += [mk.disc(mk.vadd(c2, mk.vmul(d2, 0.004)), d2, 0.045, 16, "Mat_Black", up=(0, 1, 0)), mk.torus(mk.vadd(c2, mk.vmul(d2, 0.003)), d2, 0.047, 0.005, 20, 6, "Mat_Frame")]
    G.static("Landing_Light", "Exterior", merge(lamp))
    G.MUST["landing_light"] = mk.vadd(c, mk.vmul(down, 0.03))

    small = []
    for sx in (1.0, -1.0):  # air scoop on each side of the nose, step and handles to the canopy (starboard) [plan]
        p, n = side_pt(P.st(0.93), P.la(-0.17), sx)
        small.append(mk.sphere(mk.vadd(p, mk.vmul(n, 0.019)), 0.05, 12, 8, "Mat_Khaki", (0.45, 1.3, 0.55)))
    for s, z in ((3.05, 0.42), (3.40, 0.42)):
        p, n = side_pt(P.st(s), P.la(z), 1.0)
        small.append(mk.polytube([p, mk.vadd(p, mk.vmul(n, 0.035)), mk.vadd(p, (0.035 * n[0], -0.16, 0.035 * n[2])), mk.vadd(p, (0, -0.16, 0))], 0.007, 8, "Mat_Steel_Dark"))
    tail = (0.0, -S1 + 0.026, 0.004)
    small.append(mk.sphere(tail, 0.022, 12, 8, "Mat_Lamp_White", (0.8, 1.2, 0.8)))
    G.static("Fittings", "Exterior", merge(small))
