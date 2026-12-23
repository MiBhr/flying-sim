"""Fuselage of the B-25J (b25): skin, glazing, doors and hatches, turrets, blisters, fittings.

The skin is lofted through cross-sections with straight sides (plan_data.FUS_*); windows, doors and
hatches are cut into it along their outlines (geom.cut). Same frame as geom.py.
"""

import math

import geom as G
import plan_data as P
from lib import meshkit as mk
from lib.meshkit import interp, lerp, merge

_TOP, _BOT, _HW = G.curve(P.FUS_TOP), G.curve(P.FUS_BOT), G.curve(P.FUS_HW)
_COR = [[(r[0], r[k]) for r in P.FUS_CORNERS] for k in range(1, 5)]
S0, S1 = 0.0, P.FUS_TOP[-1][0]
SEGS = (3, 8, 7, 12, 2)  # half ring: flat bottom, lower corner, side, upper corner, flat top
Z = P.Z_SCALE
W = 0.7175  # half width between the cockpit and the waist


def fus_zt(s):
    return _TOP(s) * Z


def fus_zb(s):
    return _BOT(s) * Z


def cross_section(s):
    """Half width, bottom, top and the corner sizes (bottom across, up; top across, down) at s."""
    w, zb, zt = _HW(s), fus_zb(s), fus_zt(s)
    bx, bz, tx, tz = (interp(s, t) for t in _COR)
    return w, zb, zt, bx * w, bz * (zt - zb), tx * w, tz * (zt - zb)


def fus_x_at(s, z):
    """Half width of the skin at station s and height z (0 outside it)."""
    w, zb, zt, bx, bz, tx, tz = cross_section(s)
    if z <= zb or z >= zt:
        return 0.0
    if z < zb + bz:
        return w - bx + bx * math.sqrt(max(1 - ((zb + bz - z) / bz) ** 2, 0.0))
    if z > zt - tz:
        return w - tx + tx * math.sqrt(max(1 - ((z - zt + tz) / tz) ** 2, 0.0))
    return w


def top_z(s, x):
    w, _, zt, _, _, tx, tz = cross_section(s)
    u = max(abs(x) - (w - tx), 0.0) / tx
    return zt - tz * (1 - math.sqrt(max(1 - u * u, 0.0)))


def bot_z(s, x):
    w, zb, _, bx, bz, _, _ = cross_section(s)
    u = max(abs(x) - (w - bx), 0.0) / bx
    return zb + bz * (1 - math.sqrt(max(1 - u * u, 0.0)))


def half_ring(s):
    """Starboard half of the section from the keel to the top."""
    w, zb, zt, bx, bz, tx, tz = cross_section(s)
    n0, n1, n2, n3, n4 = SEGS
    pts = [((w - bx) * k / n0, zb) for k in range(n0)]
    pts += [(w - bx + bx * math.sin(math.pi / 2 * k / n1), zb + bz * (1 - math.cos(math.pi / 2 * k / n1))) for k in range(n1)]
    pts += [(w, lerp(zb + bz, zt - tz, k / n2)) for k in range(n2)]
    pts += [(w - tx + tx * math.cos(math.pi / 2 * k / n3), zt - tz + tz * math.sin(math.pi / 2 * k / n3)) for k in range(n3)]
    pts += [((w - tx) * (1 - k / n4), zt) for k in range(n4 + 1)]
    return [(x, -s, z) for x, z in pts]


def full_ring(s):
    r = half_ring(s)
    return r + [(-x, y, z) for x, y, z in reversed(r[1:-1])]


def skin_stations():
    st = [0.0, 0.004, 0.012, 0.03, 0.055, 0.09, 0.145, 0.21, 0.28, 0.35, 0.425, 0.50, 0.60, 0.724, 0.86, 1.0, 1.14,
          1.284, 1.43, 1.58, 1.73, 1.88, 2.04, 2.20, 2.26, 2.32, 2.38, 2.44, 2.50, 2.56, 2.63, 2.70, 2.85, 3.0]
    st += G.stations(3.0, 11.0, 0.32)[1:] + G.stations(11.0, S1, 0.25)[1:]
    return st


def side_pt(s, z, sx, off=0.0):
    """Point of the skin at (s, z) on one side, moved outwards by off, and its normal."""
    e = 0.004
    x = fus_x_at(s, z)
    dxs = (fus_x_at(s + e, z) - fus_x_at(max(s - e, 0), z)) / (2 * e)
    dxz = (fus_x_at(s, z + e) - fus_x_at(s, z - e)) / (2 * e)
    n = mk.vnorm((sx, dxs, -dxz))
    return mk.vadd((sx * x, -s, z), mk.vmul(n, off)), n


def nose_s(x, z):
    """Station at which the skin of the nose passes through (x, z)."""
    lo, hi = 0.0, 1.9
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if fus_x_at(mid, z) >= abs(x) and fus_zb(mid) < z < fus_zt(mid) else (mid, hi)
    return hi


def nose_pt(x, z, off=0.0):
    e = 0.01
    dx = (nose_s(x + e, z) - nose_s(x - e, z)) / (2 * e)
    dz = (nose_s(x, z + e) - nose_s(x, z - e)) / (2 * e)
    n = mk.vnorm((dx, 1.0, dz))
    return mk.vadd((x, -nose_s(x, z), z), mk.vmul(n, off)), n


def ring_path(s, z0, off=0.0):
    """Points and normals over the top of the section at s, from height z0 on the port side to the same height to starboard."""
    r = half_ring(s)
    pts = [p for p in r if p[2] > z0 + 0.01 and p[0] > -1e-9]
    first = side_pt(s, z0, 1.0)[0]
    right = [first] + pts
    right = [p for i, p in enumerate(right) if i == 0 or mk.vlen(mk.vsub(p, right[i - 1])) > 1e-6]
    path = [(-x, y, z) for x, y, z in right[:-1]] + list(reversed(right))
    out, nrm = [], []
    for i, p in enumerate(path):
        t = mk.vsub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)])
        nn = mk.vnorm((-t[2], 0.0, t[0]))
        nn = nn if mk.vdot(nn, (p[0], 0.0, p[2] - 0.0)) > 0 else mk.vmul(nn, -1.0)
        out.append(mk.vadd(p, mk.vmul(nn, off)))
        nrm.append(nn)
    return out, nrm


def bar_ring(s, z0, width=0.045, mat="Mat_Frame", thick=0.006):
    return G.ribbon(*ring_path(s, z0), width, thick, mat)


def bar_side(pts, sx, width=0.04, mat="Mat_Frame", thick=0.006):
    """Bar on the side of the skin through (s, z) points."""
    path = []
    for (a, b), (c, d) in zip(pts, pts[1:]):
        n = max(2, int(abs(c - a) / 0.09), int(abs(d - b) / 0.08))
        path += [(lerp(a, c, k / n), lerp(b, d, k / n)) for k in range(n)]
    path.append(pts[-1])
    got = [side_pt(s, z, sx) for s, z in path]
    return G.ribbon([g[0] for g in got], [g[1] for g in got], width, thick, mat)


def bar_nose(pts, width=0.035, mat="Mat_Frame"):
    path = []
    for (a, b), (c, d) in zip(pts, pts[1:]):
        path += [(lerp(a, c, k / 6), lerp(b, d, k / 6)) for k in range(6)]
    path.append(pts[-1])
    got = [nose_pt(x, z) for x, z in path]
    return G.ribbon([g[0] for g in got], [g[1] for g in got], width, 0.006, mat)


def bar_top(x, s0, s1, width=0.04, mat="Mat_Frame"):
    n = max(3, int((s1 - s0) / 0.1))
    pts, nrm = [], []
    for k in range(n + 1):
        s = lerp(s0, s1, k / n)
        dz = (top_z(s + 0.01, x) - top_z(s - 0.01, x)) / 0.02
        dx = (top_z(s, x + 0.01) - top_z(s, x - 0.01)) / 0.02
        pts.append((x, -s, top_z(s, x)))
        nrm.append((-dx, dz, 1.0))
    return G.ribbon(pts, nrm, width, 0.006, mat)


# ----------------------------------------------------------------------------------------------
# Skin with its openings
# ----------------------------------------------------------------------------------------------
def right(c, n):
    return c[0] > 0


def left(c, n):
    return c[0] < 0


def build_fuselage():
    m = mk.weld(mk.loft([full_ring(s) for s in skin_stations()], "Mat_Skin"), 1e-6)
    m.fm = ["Mat_Skin"] * len(m.f)
    pr = G.prism
    sf, sa = P.SILL_FWD, P.SILL_AFT
    f0, f1, f2, f3 = P.NOSE_FRAMES
    G.cut(m, pr([(-0.1, P.CHIN_Z), (f0, P.CHIN_Z), (f0, 1.0), (-0.1, 1.0)], "x"), "glass")
    G.cut(m, pr([(f0, sf), (f2, sf), (f2, 1.2), (f0, 1.2)], "x"), "glass")
    G.cut(m, pr([(f2, sa), (f3, sa), (f3, 1.2), (f2, 1.2)], "x"), "glass")

    # cockpit: the anti-glare panel, then the panes
    w0, w1 = P.WINDSCREEN
    G.cut(m, pr([(f3, 0.625), (w1 + 0.02, 0.625), (w1 + 0.02, 1.4), (f3, 1.4)], "x"), "Mat_Antiglare")
    front = lambda c, n: w0 - 0.05 < -c[1] < w1 + 0.02
    for sx in (1.0, -1.0):
        G.cut(m, pr([(sx * 0.018, 0.955), (sx * 0.33, 0.945), (sx * 0.33, 1.215), (sx * 0.018, 1.238)], "y"), "glass", front)
        # the side pane sweeps down to the sill behind the anti-glare panel [photo]
        pane = pr([(2.315, 0.965), (2.35, 0.895), (2.40, 0.825), (2.46, 0.77), (2.53, 0.722), (2.61, 0.686), (2.695, 0.665),
                   (2.695, 1.12), (2.52, 1.12), (2.44, 1.108), (2.38, 1.075), (2.335, 1.022)], "x")
        pane.append(((sx * 0.355, 0, 0), (sx, 0.0, 0.0)))
        G.cut(m, pane, "glass", front)
    z0, z1 = P.WINDOW_Z
    for (a, b), tag in ((P.WINDOW_1, "win"), (P.WINDOW_2, "glass")):
        for sel, side in ((right, "R"), (left, "L")):
            G.cut(m, pr(G.rounded(a, z0, b, z1, 0.03), "x"), tag + side if tag == "win" else tag, sel)
    # escape hatch in the roof with its four panes [plan, view from above]
    up = lambda c, n: n[2] > 0.3 and c[2] > 0.9
    h0, h1 = 2.80, 3.72
    G.cut(m, pr([(-0.46, h0), (0.46, h0), (0.46, h1), (-0.46, h1)], "z"), "hatch", up)
    for x0, x1, s1 in ((0.03, 0.20, 3.55), (0.25, 0.43, 3.30)):
        for sx in (1.0, -1.0):
            G.cut(m, pr([(sx * x0, h0 + 0.05), (sx * x1, h0 + 0.05), (sx * x1, s1), (sx * x0, s1)], "z"), "hatch_glass", up)
    # waist windows, turret ring, the tail gunner's cut-out
    wz0, wz1 = P.WAIST_Z
    for side, sel in (("R", right), ("L", left)):
        a, b = P.WAIST[side]
        G.cut(m, pr([(a, wz0), (b, wz0), (b, wz1), (a, wz1)], "x"), "open", sel)
    G.cut(m, pr(G.ring_outline(0.0, P.TURRET_S, P.TURRET_R - 0.03), "z"), "open", up)
    G.cut(m, pr([(-0.29, 14.98), (0.29, 14.98), (0.27, 15.84), (-0.27, 15.84)], "z"), "open", lambda c, n: n[2] > 0.3 and c[2] > 0.5)
    # underneath
    low = lambda c, n: c[2] < -0.3 and n[2] < 0.25
    b0, b1 = P.BOMB_BAY
    for sx, side in ((1.0, "R"), (-1.0, "L")):
        G.cut(m, pr([(0.0, -1.2), (sx * 0.9, -1.2), (sx * 0.9, -0.64), (0.0, -0.64)], "y")
              + [((0, -b0, 0), (0, -1.0, 0)), ((0, -b1, 0), (0, 1.0, 0))], f"bay{side}", low)
    G.cut(m, pr([(-0.17, 1.62), (0.23, 1.62), (0.23, 3.10), (-0.17, 3.10)], "z"), "nose_door", low)
    for tag, (a, b), hw in (("hatch_fwd", P.HATCH_FWD, 0.31), ("hatch_aft", P.HATCH_AFT, 0.27)):
        G.cut(m, pr(G.rounded(-hw, a, hw, b, 0.05), "z"), tag, low)

    shell = [("solidify", 0.006, "Mat_Interior")]
    glass, m = G.take(m, "glass")
    opened, m = G.take(m, "open")
    del opened

    def finish(p, mat=None, angle=35.0):
        if mat:
            p.set_mat(mat)
        p.smooth_angle = angle
        return p

    static = G.static
    parts = {}
    for t in ("winR", "winL", "hatch", "hatch_glass", "bayR", "bayL", "nose_door", "hatch_fwd", "hatch_aft"):
        parts[t], m = G.take(m, t)
    static("Fuselage", "Exterior", finish(m), mods=shell)
    static("Glazing", "Exterior", finish(glass, "Mat_Glass", 60.0))

    def window(side, sx):
        s = P.WINDOW_1[0]
        G.pivot(f"Window_{'Copilot' if sx > 0 else 'Pilot'}", "Exterior", (sx * 0.6, -s, z0),
                finish(parts["win" + side], "Mat_Glass", 60.0),
                extras=G.control("Z", 0.0, 0.44, "sliding_window", "aft_open", "m"))
    G.both(window)
    aft_edge = (0.0, -h1, fus_zt(h1))
    G.pivot("Hatch_Cockpit", "Exterior", aft_edge, finish(parts["hatch"], "Mat_Skin"), mods=shell,
            hinge_axes=G.hinge_frame((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), extras=G.control("X", 0.0, 95.0, "hatch", "open"))
    G.child_mesh("Hatch_Cockpit_Glazing", "Hatch_Cockpit", finish(parts["hatch_glass"], "Mat_Glass", 60.0))

    doors = []

    def bay(side, sx):
        ha, hb = ((sx * fus_x_at(s, -0.64), -s, -0.64) for s in P.BOMB_BAY)
        door = finish(parts["bay" + side], "Mat_Skin")
        G.pivot(f"Bomb_Door_{side}", "Exterior", ha, door, mods=shell,
                hinge_axes=G.door_frame(mk.vsub(hb, ha), (-sx, 0.0, -0.4)), extras=G.control("X", 0.0, 88.0, "door", "open"))
        doors.append(f"Bomb_Door_{side}")
    G.both(bay)
    G.MUST["bomb_doors"] = doors
    G.pivot("Gear_Door_Nose", "Exterior", (0.23, -1.62, bot_z(1.62, 0.23)), finish(parts["nose_door"], "Mat_Skin"), mods=shell,
            hinge_axes=G.door_frame((0.0, -1.48, bot_z(3.10, 0.23) - bot_z(1.62, 0.23)), (-1.0, 0.0, 0.0)),
            extras=G.control("X", 0.0, 95.0, "door", "open"))
    for name, tag, s in (("Hatch_Fwd", "hatch_fwd", P.HATCH_FWD[0]), ("Hatch_Aft", "hatch_aft", P.HATCH_AFT[0])):
        G.pivot(name, "Exterior", (0.0, -s, fus_zb(s)), finish(parts[tag], "Mat_Skin"), mods=shell,
                hinge_axes=G.door_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)), extras=G.control("X", 0.0, 100.0, "hatch", "open"))
    _frames()
    _waist()
    _dorsal_turret()
    _tail_station()
    _guns()
    _fittings()
    _markings()


def _frames():
    f0, f1, f2, f3 = P.NOSE_FRAMES
    sf, sa = P.SILL_FWD, P.SILL_AFT
    b = [bar_ring(f1, sf), bar_ring(f2, sf), bar_ring(f3, sa, 0.055), bar_ring(f0, sf, 0.05)]
    for sx in (1.0, -1.0):
        b.append(bar_side([(f0, sf), (f2, sf), (f2, sa), (f3, sa)], sx, 0.05))
        b.append(bar_side([(f0, 0.30), (f1, 0.37), (f2, 0.475), (f3, 0.52)], sx))
        b.append(bar_top(sx * 0.17, f0 + 0.02, f3))
        b.append(bar_side([(f0, P.CHIN_Z), (f0, sf)], sx, 0.05))
        x = fus_x_at(0.40, sf)  # from the corner of the sill round the front to the gun mount
        b.append(bar_nose([(sx * x, sf + 0.01), (sx * 0.20, -0.02), (sx * 0.13, 0.0)], 0.045))
        b.append(bar_nose([(sx * 0.15, -0.03), (sx * 0.15, -0.30), (sx * 0.12, -0.55)]))
        b.append(bar_nose([(sx * 0.10, 0.16), (sx * 0.17, 0.42)]))
    b.append(bar_nose([(-0.15, -0.28), (0.15, -0.28)]))
    # windscreen: centre post, sill, side posts, roof bow
    for x in (0.0, 0.343, -0.343):
        pts, nrm = [], []
        for k in range(9):
            z = lerp(0.935, 1.245 if x == 0 else 1.215, k / 8)
            s = _screen_s(x, z)
            pts.append((x, -s, z))
            nrm.append((0.4 * x, 1.0, 1.0))
        b.append(G.ribbon(pts, nrm, 0.035, 0.007, "Mat_Frame"))
    for z in (0.945, 1.225):
        pts = [(x, -_screen_s(x, z), z) for x in (lerp(-0.345, 0.345, k / 12) for k in range(13))]
        b.append(G.ribbon(pts, [(0.4 * p[0], 1.0, 1.0) for p in pts], 0.03, 0.007, "Mat_Frame"))
    b.append(bar_ring(P.WINDSCREEN[1] + 0.02, 0.64, 0.05))
    for sx in (1.0, -1.0):
        b.append(bar_side([(3.245, 0.64), (3.245, 1.12)], sx))
        b.append(bar_side([(2.73, 0.635), (3.77, 0.635)], sx, 0.03))
        b.append(bar_side([(2.73, 1.115), (3.77, 1.115)], sx, 0.03))
    m = merge(b)
    m.smooth_angle = 30.0
    G.static("Glazing_Frames", "Exterior", m)


def _screen_s(x, z):
    """Station of the windscreen at (x, z)."""
    lo, hi = 2.1, 2.75
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if top_z(mid, x) >= z else (mid, hi)
    return hi


def _waist():
    """Bulged panes of the waist guns with their fairings above and below [plan, detail 4; photo]."""
    z0, z1 = P.WAIST_Z

    def make(side, sx):
        a, b = P.WAIST[side]

        def pt(i, j, grow=0.0):
            s = lerp(a - grow, b + grow, i)
            z = lerp(z0 - 0.30, z1 + 0.30, j)
            t = 2 * (z - (z0 + z1) / 2) / (z1 - z0 + 0.60)
            zz = z
            x = fus_x_at(s, min(max(z, fus_zb(s) + 0.05), fus_zt(s) - 0.05))
            bulge = P.WAIST_BULGE * max(1 - t * t, 0.0) ** 0.75
            edge = min(1.0, 1.0)
            return (sx * (x + 0.004 + bulge * edge), -s, zz)
        jz = (0.30 / (z1 - z0 + 0.60), 1 - 0.30 / (z1 - z0 + 0.60))
        pane = mk.sheet(lambda i, j: pt(i, lerp(jz[0], jz[1], j)), 6, 10, "Mat_Glass")
        fair = [mk.sheet(lambda i, j, lo=lo, hi=hi: pt(i, lerp(lo, hi, j)), 6, 8, "Mat_Skin") for lo, hi in ((0.0, jz[0]), (jz[1], 1.0))]
        for i in (0.0, 1.0):  # the ends of the bulge
            path = [pt(i, k / 16) for k in range(17)]
            for lo, hi in ((0, 16),):
                e = mk.Mesh("Mat_Skin")
                e.v = path[lo:hi + 1] + [(sx * (fus_x_at(-p[1], min(p[2], fus_zt(-p[1]) - 0.05)) - 0.002), p[1], p[2]) for p in path[lo:hi + 1]]
                n = hi - lo + 1
                for k in range(n - 1):
                    e.face((k, k + 1, n + k + 1, n + k), "Mat_Skin" if not jz[0] < (k + 0.5) / 16 < jz[1] else "Mat_Glass")
                fair.append(e)
        f = merge(fair)
        f.smooth_angle = 50.0
        pane.smooth_angle = 60.0
        G.static(f"Waist_Fairing_{side}", "Exterior", f)
        G.static(f"Waist_Window_{side}", "Exterior", pane)
        fr = []
        for i in (0.0, 0.62, 1.0):
            path = [pt(i, lerp(jz[0], jz[1], k / 10)) for k in range(11)]
            fr.append(G.ribbon(path, [(sx, 0, (2 * k / 10 - 1) * 0.3) for k in range(11)], 0.03, 0.006, "Mat_Frame"))
        for j in (jz[0], jz[1]):
            path = [pt(k / 6, j) for k in range(7)]
            fr.append(G.ribbon(path, [(sx, 0, 0)] * 7, 0.03, 0.006, "Mat_Frame"))
        G.static(f"Waist_Frames_{side}", "Exterior", merge(fr))
        gp = pt(0.62, 0.50)  # gun in a round boot in the middle of the pane, pointing out and aft
        d = mk.vnorm((sx * 0.45, -1.0, -0.05))
        g = merge([mk.sphere(gp, 0.10, 14, 8, "Mat_Canvas", (0.6, 1.0, 1.0)), mg50(gp, d, 0.95, 0.62)])
        G.pivot(f"Gun_Waist_{side}", "Exterior", gp, g, extras={
            "control": G.control("Y", -45.0, 45.0, "gun_traverse", "left")["control"], "mount": _mount("flexible", d)})
        G.MUST.setdefault("gun_nodes", []).append(f"Gun_Waist_{side}_Mesh")
        G.MUST.setdefault("eye", {})[side] = gp
    G.both(make)


def _mount(kind, d):
    return {"kind": kind, "calibre_mm": 12.7, "type": "Browning M2", "rest_direction_m": [round(v, 6) for v in d]}


def mg50(p, d, out, back, mat="Mat_Gun"):
    """Browning .50 through p along d: cooling jacket and barrel outside, receiver inside."""
    d = mk.vnorm(d)
    at = lambda t: mk.vadd(p, mk.vmul(d, t))
    parts = [mk.tube(at(-0.10), at(out - 0.10), 0.021, 12, mat), mk.tube(at(out - 0.12), at(out), 0.014, 10, mat, 0.017)]
    for k in range(int((out - 0.2) / 0.075)):  # the holes of the jacket read as rings
        t = 0.06 + 0.075 * k
        parts.append(mk.tube(at(t), at(t + 0.03), 0.0235, 12, mat))
    if back > 0:
        parts.append(mk.obox(at(-back), at(-0.10), 0.075, 0.13, mat))
        parts.append(mk.obox(at(-back - 0.05), at(-back), 0.10, 0.05, mat))
    m = merge(parts)
    m.smooth_angle = 40.0
    return m


def _dorsal_turret():
    """Bendix turret [plan, detail 3; photo]: ring, frame and dome turn, the guns elevate."""
    c = (0.0, -P.TURRET_S, 1.265 * Z - 0.03)
    r, h = P.TURRET_R, P.TURRET_TOP - c[2]

    def dome(a, e, off=0.0):
        """a round the ring from the guns' side (aft), e 0..90 upwards."""
        k = 2 / 2.7
        rr = (r + off) * math.cos(math.radians(e)) ** k
        return (c[0] + rr * math.sin(math.radians(a)), c[1] - rr * math.cos(math.radians(a)), c[2] + (h + off) * math.sin(math.radians(e)) ** k)
    es = [0, 8, 18, 28, 39, 50, 61, 71, 80, 86, 89.99]
    glass = mk.weld(mk.loft([[dome(360 * k / 36, e) for k in range(36)] for e in es], "Mat_Glass"))
    glass.smooth_angle = 60.0
    parts = [mk.lathe([(r - 0.02, -0.05), (r + 0.035, -0.05), (r + 0.035, 0.03), (r - 0.02, 0.045)], c, (0, 0, 1), 36, "Mat_Alu_Trim")]
    for x in (-0.30, -0.11, 0.11, 0.30):  # bows over the top, fore and aft, beside the gun slots
        pts, nrm = [], []
        for k in range(25):
            t = math.pi * k / 24
            y = r * 0.995 * math.cos(t)
            lim = math.sqrt(max(r * r - x * x, 0))
            y = lim * math.cos(t)
            rho = math.hypot(x, y) / r
            z = c[2] + h * max(1 - min(rho, 1.0) ** 2.7, 0.0) ** (1 / 2.7)
            pts.append((x, c[1] - y, z))
            nrm.append((x * 0.5, -y, 0.35 + z - c[2]))
        parts.append(G.ribbon(pts, nrm, 0.03, 0.006, "Mat_Alu_Trim"))
    pts = [dome(90, e) for e in es[:-1]] + [dome(270, e) for e in reversed(es[:-1])]
    parts.append(G.ribbon(pts, [mk.vsub(p, mk.vadd(c, (0, 0, -0.1))) for p in pts], 0.045, 0.006, "Mat_Alu_Trim"))
    frame = merge(parts)
    G.pivot("Turret_Dorsal", "Exterior", c, frame, extras={**G.control("Y", 0.0, 360.0, "turret_traverse", "left", wraps=True),
                                                         "mount": _mount("Bendix, two guns", (0, -1, 0))})
    G.child_mesh("Turret_Dorsal_Glazing", "Turret_Dorsal", glass)
    tr = (0.0, c[1] + 0.05, c[2] + 0.16)
    guns = [mg50((x, c[1] - r * 0.9, tr[2]), (0, -1, 0), 0.80, 0.60) for x in (-0.205, 0.205)]
    guns.append(mk.tube((-0.27, tr[1], tr[2]), (0.27, tr[1], tr[2]), 0.03, 12, "Mat_Gun"))
    guns.append(mk.box((0.0, tr[1] - 0.10, tr[2] + 0.09), (0.10, 0.16, 0.10), "Mat_Black"))
    G.pivot("Turret_Dorsal_Guns", "Turret_Dorsal", tr, merge(guns), extras=G.control("X", -85.0, 7.0, "gun_elevation", "muzzles_down"))
    col = [mk.tube((0, c[1], c[2] - 0.05), (0, c[1], -0.42), 0.055, 14, "Mat_Interior"),
           mk.torus((0, c[1], c[2] - 0.06), (0, 0, 1), r - 0.06, 0.02, 36, 8, "Mat_Steel_Dark"),
           mk.box((0, c[1] + 0.02, -0.12), (0.40, 0.30, 0.05), "Mat_Leather"),
           mk.box((0.0, c[1], 0.62), (0.30, 0.34, 0.26), "Mat_Radio"),
           mk.obox((-0.16, c[1], -0.44), (0.16, c[1], -0.44), 0.22, 0.03, "Mat_Steel_Dark")]
    for x in (-0.33, 0.33):
        col.append(mk.box((x, c[1] - 0.06, 0.83), (0.12, 0.30, 0.34), "Mat_Interior"))  # ammunition
        col.append(mk.tube((x * 0.6, c[1], 0.62), (x, c[1] - 0.05, c[2] - 0.05), 0.018, 8, "Mat_Steel"))
    G.child_mesh("Turret_Dorsal_Column", "Turret_Dorsal", merge(col), lod=False)
    G.MUST["gun_nodes"].append("Turret_Dorsal_Guns_Mesh")
    G.MUST["eye_turret"] = (0.0, c[1] + 0.18, c[2] + 0.22)


def _tail_station():
    """The tail gunner's canopy, the canvas boot and the twin guns [plan, detail 5; photo]."""
    hw, hh = (G.curve([(r[0], r[k]) for r in P.TAIL_CANOPY]) for k in (1, 2))

    def ring(s, off=0.0, n=16):
        w, h = hw(s) + off, hh(s) + off
        base = fus_zt(s)
        out = []
        for k in range(n + 1):
            a = math.pi * k / n
            x = w * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a))
            lo = top_z(s, x) - 0.012
            out.append((x, -s, max(lo, lo + (base + h - lo) * math.sin(a) ** 0.75)))
        return out
    st = G.stations(P.TAIL_CANOPY[0][0], 15.02, 0.11) + [15.04, 15.12, 15.2, 15.35, 15.46, 15.58, 15.67, 15.76, 15.82, 15.88, 15.92, 15.95]
    m = mk.loft([ring(s) for s in st], None, closed=False, ring_mats=lambda i, j: "Mat_Skin" if st[i] < 15.03 else "Mat_Glass")
    metal, glass = G.take(m, "Mat_Skin")
    metal.smooth_angle, glass.smooth_angle = 40.0, 60.0
    G.static("Tail_Canopy_Fairing", "Exterior", metal)
    G.static("Tail_Canopy_Glazing", "Exterior", glass)
    fr = []
    for s in (15.04, 15.35, 15.76, 15.95):
        r = ring(s, 0.002)
        fr.append(G.ribbon(r, [(p[0], 0.0, p[2] - fus_zt(s) + 0.12) for p in r], 0.035, 0.006, "Mat_Frame"))
    for k in (0, 4, 12, 16):
        r = [ring(s, 0.002)[k] for s in st if s >= 15.03]
        fr.append(G.ribbon(r, [(p[0], 0.0, p[2] - fus_zt(-p[1]) + 0.12) for p in r], 0.03, 0.006, "Mat_Frame"))
    G.static("Tail_Canopy_Frames", "Exterior", merge(fr))
    end = full_ring(S1)
    c = (0.0, -S1, (fus_zt(S1) + fus_zb(S1)) / 2)
    rings = [end] + [[mk.vadd((lerp(c[0], p[0], k), p[1] - d, lerp(c[2], p[2], k)), (0, 0, 0)) for p in end]
                     for k, d in ((0.985, 0.03), (0.93, 0.05), (0.88, 0.055), (0.82, 0.11), (0.66, 0.20), (0.40, 0.27), (0.0, 0.30))]
    boot = mk.weld(mk.loft(rings, None, ring_mats=lambda i, j: "Mat_Skin" if i < 2 else "Mat_Canvas"))
    boot.smooth_angle = 50.0
    G.static("Tail_Boot", "Exterior", boot)
    p = (0.0, -15.85, c[2] + 0.10)
    guns = merge([mg50((x, -16.20, p[2]), (0, -1, 0), 0.72, 0.60) for x in (-0.10, 0.10)])
    G.pivot("Turret_Tail", "Exterior", p, mk.tube((0, p[1], p[2] - 0.16), (0, p[1], p[2] + 0.02), 0.03, 10, "Mat_Steel_Dark"),
            extras={**G.control("Y", -33.0, 33.0, "gun_traverse", "left"), "mount": _mount("Bell, two guns", (0, -1, 0))})
    G.pivot("Turret_Tail_Guns", "Turret_Tail", p, guns, extras=G.control("X", -33.0, 33.0, "gun_elevation", "muzzles_down"))
    G.MUST["gun_nodes"].append("Turret_Tail_Guns_Mesh")
    G.MUST["eye_tail"] = (0.0, -15.38, fus_zt(15.38) + 0.24)
    # bumper under the tail
    a, b = 14.27, 14.79
    prof = [mk.circle_ring((0.0, -lerp(a, b, t), bot_z(lerp(a, b, t), 0) + 0.03 - 0.20 * math.sin(math.pi * t) ** 0.8), (1, 0, 0), (0, 0, 1),
                           max(0.07 * math.sin(math.pi * t) ** 0.6, 1e-4), 12, max(0.10 * math.sin(math.pi * t) ** 0.6, 1e-4))
            for t in (k / 10 for k in range(11))]
    bump = mk.weld(mk.loft(prof, "Mat_Skin"))
    bump.smooth_angle = 50.0
    G.static("Tail_Bumper", "Exterior", bump)


def _guns():
    """Nose guns and the four package guns in their blisters [plan, detail 8; photo]."""
    p, n = nose_pt(0.0, 0.075)
    d = mk.vnorm((0.0, 1.0, -0.10))
    ball = merge([mk.sphere(p, 0.075, 16, 10, "Mat_Gun"), mk.torus(mk.vadd(p, mk.vmul(n, 0.004)), n, 0.10, 0.014, 24, 8, "Mat_Frame"), mg50(p, d, 0.92, 0.55)])
    G.pivot("Gun_Nose", "Exterior", p, ball, extras={"control": G.control("X", -30.0, 30.0, "gun_elevation", "muzzle_up")["control"], "mount": _mount("flexible", d)})
    G.MUST["gun_nodes"].append("Gun_Nose_Mesh")
    f, fn = nose_pt(0.20, -0.08)
    G.static("Gun_Nose_Fixed", "Exterior", merge([mg50(f, (0, 1, 0), 0.30, 0.95), mk.torus(f, fn, 0.045, 0.012, 20, 8, "Mat_Frame")]))
    G.MUST["gun_nodes"].append("Gun_Nose_Fixed")
    s0, s1 = P.BLISTER_S
    body, guns = [], []
    for z0, z1, xo in P.BLISTERS:
        zc, hh = (z0 + z1) / 2, (z1 - z0) / 2

        def f(u):
            if u < 0.28:
                return math.sqrt(max(1 - (1 - u / 0.28) ** 2, 0.0))
            return 1 - ((u - 0.28) / 0.72) ** 2.3
        us = [0.0, 0.008, 0.03, 0.07, 0.12, 0.19, 0.28, 0.38, 0.48, 0.58, 0.68, 0.78, 0.87, 0.94, 0.98, 1.0]
        rings = []
        for u in us:
            s, k = lerp(s0, s1, u), max(f(u), 0.0)
            ring = []
            for j in range(15):
                a = math.pi * (j / 14 - 0.5)
                z = zc + hh * max(k, 0.02) ** 0.8 * math.sin(a)
                x = fus_x_at(s, z)
                ring.append((x - 0.004 + (xo - W) * k * math.cos(a) ** 0.8, -s, z))
            rings.append(ring)
        b = mk.loft(rings, "Mat_Skin", closed=False)
        b.smooth_angle = 50.0
        body.append(b)
        x = W + 0.55 * (xo - W)
        gp = (x, -(s0 + 0.055), zc + 0.02)
        guns += [mg50(gp, (0, 1, 0), 0.62, 0.0), mk.tube(mk.vadd(gp, (0, -0.04, 0)), mk.vadd(gp, (0, 0.035, 0)), 0.045, 16, "Mat_Alu_Trim", 0.034)]
        guns.append(mk.box((W + 0.92 * (xo - W) * 0.75, -(s0 + 0.62), zc - hh * 0.72), (0.03, 0.17, 0.045), "Mat_Black"))
    bm, gm = merge(body), merge(guns)
    G.both(lambda side, sx: static_pair(side, sx, bm, gm))


def static_pair(side, sx, bm, gm):
    G.static(f"Blisters_{side}", "Exterior", G.sided(bm, sx))
    G.static(f"Guns_Package_{side}", "Exterior", G.sided(gm, sx))
    G.MUST["gun_nodes"].append(f"Guns_Package_{side}")


def _fittings():
    """Masts, loop aerial, ventilator outlets, beacon, wires [plan, photo]."""
    def mast(s, h, lean, chord):
        z = fus_zt(s)
        rings = []
        for t in (0.0, 0.5, 0.97, 1.0):
            c, th = lerp(chord, chord * 0.55, t), lerp(0.03, 0.014, t) * (1 if t < 1 else 0.4)
            o = (0.0, -s - lean * t, z - 0.01 + h * t)
            rings.append([(o[0] + th / 2 * math.sin(a) * (0.75 + 0.25 * math.cos(a)), o[1] + c / 2 * math.cos(a), o[2]) for a in (2 * math.pi * k / 16 for k in range(16))])
        m = mk.loft(rings, "Mat_White", cap_end=True)
        m.smooth_angle = 60.0
        return m
    G.static("Aerial_Masts", "Exterior", merge([mast(4.05, 0.40, 0.16, 0.13), mast(7.45, 0.34, 0.16, 0.12)]))
    z = fus_zt(9.68)
    G.static("Aerial_Whip", "Exterior", merge([mk.tube((0, -9.68, z - 0.01), (0, -9.90, z + 0.52), 0.004, 6, "Mat_Black"), mk.sphere((0, -9.68, z), 0.02, 8, 6, "Mat_Black")]))
    s, z = 9.90, fus_zt(9.90)
    G.static("Beacon", "Exterior", merge([mk.tube((0, -s - 0.08, z - 0.01), (0, -s - 0.08, z + 0.02), 0.055, 16, "Mat_Alu_Trim"),
                                          mk.sphere((0, -s - 0.08, z + 0.05), 0.045, 12, 8, "Mat_Lamp_Red", (1, 1, 1.3))]))
    c = (0.0, -3.40, -1.17)
    loop = [mk.sphere(c, 0.105, 20, 14, "Mat_Black", (1.0, 2.6, 1.0)), mk.strut((0, -3.36, fus_zb(3.36) + 0.02), (0, -3.38, -1.08), 0.16, 0.05, 14, "Mat_Alu_Trim")]
    G.static("Loop_Aerial", "Exterior", merge(loop))
    G.static("Ventral_Mast", "Exterior", mk.strut((0, -1.53, bot_z(1.53, 0) + 0.02), (0, -1.60, bot_z(1.53, 0) - 0.20), 0.07, 0.018, 12, "Mat_Alu_Trim"))
    vents = []
    for z in (0.47,):  # cabin air outlets beside the glazing [photo]
        p, n = side_pt(1.98, z, 1.0)
        e = mk.vadd(side_pt(2.24, z - 0.01, 1.0)[0], (0.055, 0, 0))
        vents += [mk.sphere(p, 0.062, 14, 10, "Mat_Alu_Trim", (0.95, 1.25, 1.0)), mk.tube(mk.vadd(p, (0.02, -0.02, 0)), e, 0.048, 14, "Mat_Alu_Trim", 0.038, caps=False),
                  mk.disc(mk.vadd(e, (0, 0.02, 0)), (0, -1, 0), 0.038, 14, "Mat_Black")]
    vm = merge(vents)
    G.both(lambda side, sx: G.static(f"Vent_Outlet_{side}", "Exterior", G.sided(vm, sx)))
    bumps = merge([mk.sphere((x, -6.27, top_z(6.27, x)), 0.10, 14, 8, "Mat_Skin", (0.8, 1.7, 0.55)) for x in (-0.28, 0.28)])
    G.static("Gun_Deflectors", "Exterior", bumps)
    G.static("Tail_Light", "Exterior", merge([mk.sphere((sx * P.FIN_X, -15.80, 0.95), 0.022, 10, 6, "Mat_Lamp_White") for sx in (-1, 1)]))


def _markings():
    uv, off = G.MUST["uv"], 0.004

    def side_sheet(s_left, s_right, z0, z1):
        """Seen from starboard: the nose is on the right, so s falls from left to right."""
        return lambda i, j: side_pt(lerp(s_left, s_right, i), lerp(z0, z1, j), 1.0, off)[0]

    def wrapped_sheet(s_left, s_right, zc, h):
        """The same for a marking that reaches round the bottom: heights below zc are measured along the skin."""
        rings = {}

        def point(i, j):
            s, v = lerp(s_left, s_right, i), lerp(-h, h, j)
            if v >= 0.0:
                return side_pt(s, zc + v, 1.0, off)[0]
            if s not in rings:
                zb = fus_zb(s)
                line = [(fus_x_at(s, z), z) for z in (lerp(zc, zb, 1.0 - (1.0 - k / 160) ** 2) for k in range(161))]
                rings[s] = line
            left = -v
            for a, b in zip(rings[s], rings[s][1:]):
                d = math.hypot(b[0] - a[0], b[1] - a[1])
                if d > 1e-9 and left <= d:
                    x, z = lerp(a[0], b[0], left / d), lerp(a[1], b[1], left / d)
                    n = ((a[1] - b[1]) / d, (b[0] - a[0]) / d)  # outwards in the section
                    return (x + n[0] * off, -s, z + n[1] * off)
                left -= d
            raise ValueError("marking longer than the section")
        return point
    from art import NOSE_AREA, NOSE_CELLS

    s0, s1, z0, z1 = NOSE_AREA  # drawn as seen from starboard; the port side shows the mirror picture with its own lettering
    for side, sx in (("R", 1.0), ("L", -1.0)):
        key = "nose_" + side
        G.decal(f"Nose_Art_{side}", "Exterior", side_sheet(s1, s0, z0, z1), uv[key] if sx > 0 else G.flip(uv[key]), *NOSE_CELLS, sx < 0)
        r = uv["star"] if sx > 0 else G.flip(uv["star"])
        G.decal(f"Fuselage_Star_{side}", "Exterior", wrapped_sheet(11.93 + 1.42, 11.93 - 1.42, 0.14, 1.42 / 1.92), r, 24, 24, sx < 0)
        r = uv["caf"] if sx > 0 else G.flip(uv["caf"])
        G.decal(f"CAF_Badge_{side}", "Exterior", side_sheet(4.72, 3.86, 0.42, 0.85), r, 8, 8, sx < 0)
        r = uv["owner"] if sx > 0 else G.flip(uv["owner"])
        G.decal(f"Owner_Text_{side}", "Exterior", side_sheet(14.72, 13.42, 0.22, 0.60), r, 10, 4, sx < 0)
