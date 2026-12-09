"""Cockpits of the Bristol F.2B: pilot in front, observer with the Scarff ring behind.

Owner's rule: do not guess. Each item names its source in the comment:
  [photo]   booklet back cover eedaeb0d, the cockpit crop of the Krakow exhibit (pilot's panel looking forward);
            positions measured on the crop and scaled by the Vickers receiver / cockpit width
            (README "Cockpit photo calibration")
  [legend]  Rozwadowski structure view, legend numbers 13-24 (position from the drawing)
  [booklet] DRAF booklet drawings b519729c / dedc1d86 (Scarff ring, Lewis, seats, tanks)
  [assumed] not visible in any reference: shape assumed, listed in README "Open points"
None of the dial faces can be read: the dials are Instr_P_<letter> with an "unidentified" generic scale and
unlabelled graduated faces. Same frame as geom.py (+Y nose, +X starboard, +Z up, datum at the hub face).
"""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import merge

# ---- pilot ----------------------------------------------------------------------------------
BY = -1.98  # pilot-side face of the instrument panel [photo: panel at the front edge of the opening]
PANEL_Z0 = 0.196  # lower edge of the panel board [photo]
PANEL_SPLIT_X = -0.20  # plywood board right of this, olive side panel left of it [photo]
FLOOR_Z = -0.40
FLOOR_S = (1.55, 2.28)  # pilot's foot boards, ahead of the lower tank [assumed]
SEAT_S, SEAT_Z = 2.50, -0.04  # seat pan centre / height [legend 24 position; height assumed]
STICK_O = (0.0, -2.18, FLOOR_Z)  # [legend 21 position]
STICK_LEN = 0.62
RUDDER_BAR = (0.0, -1.70, -0.32)  # [legend 22 position]
COMPASS = (0.0, -2.24, 0.46)  # [legend 16 position; en.wikipedia: compass on the centre line ahead of the pilot]
THROTTLE_S = 2.10  # [legend 18: left side; photo: lever with a flat grip lower left]

# fuel tanks [legend 14: main tank between the engine and the pilot, a second one under the pilot's seat;
# web: 45 gal = 205 L in all]: (s0, s1, z0, z1, half width)
TANK_MAIN = (1.30, 1.92, 0.06, 0.44, 0.33)
TANK_LOWER = (2.30, 2.75, -0.43, -0.28, 0.32)

# ---- observer -------------------------------------------------------------------------------
OBS_FLOOR_Z = -0.42
OBS_FLOOR_S = (2.76, 3.45)
OBS_SEAT_S, OBS_SEAT_Z = 3.25, 0.02  # [legend 20 position, "ruchomy fotel": swivel; height assumed]
ARCH_H = 0.24  # Scarff elevating arch rise above the ring [booklet b519729c, proportion]
DRUM_R, DRUM_T = 0.135, 0.075  # Lewis 97-round drum [web: ~ 11 in diameter]
DRUMS_S = (2.92, 3.20)  # drum pegs on each inner side wall [legend 19 position]

GENERIC_SCALE = [(0.0, -135.0), (1.0, 135.0)]  # unidentified dials: 0..1 over 270 deg

INSIDE = []  # mesh nodes that build.py checks against the fuselage skin


def inside_static(name, parent, mesh, **kw):
    G.static(name, parent, mesh, **kw)
    INSIDE.append(name)


def _clear_hw(s0, s1, z0, z1, margin):
    """Largest half width that stays inside the skin over a station range and height range."""
    hw = 9.0
    for k in range(9):
        s = s0 + (s1 - s0) * k / 8
        for z in (z0, z1):
            hw = min(hw, G.fus_x_at(s, z))
    return hw - margin


def _scale_extras(quantity, unit, scale, n=9, wraps=False):
    """Clock-angle scale -> extras.instrument (rotation about the dial normal, rest at scale[0])."""
    v0, c0 = scale[0]
    v1, c1 = scale[-1]
    pts = []
    for k in range(n):
        v = v0 + (v1 - v0) * k / (n - 1)
        c = c0 + (c1 - c0) * (v - v0) / (v1 - v0)
        pts.append({"value": round(v, 6), "angle_deg": round(-(c - c0), 6)})
    return {"instrument": {"quantity": quantity, "unit": unit, "axis": "Z", "wraps": wraps,
                           "scale": pts}}


def _clip_x(outline, x0, keep_right):
    """Clip a polygon [(x, z)] by the vertical line x = x0 (Sutherland-Hodgman, one plane)."""
    def inside(p):
        return p[0] >= x0 if keep_right else p[0] <= x0

    out = []
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        if inside(p):
            out.append(p)
        if inside(p) != inside(q):
            t = (x0 - p[0]) / (q[0] - p[0])
            out.append((x0, p[1] + t * (q[1] - p[1])))
    return out


def _gauge(name, parent, cx, cz, r, uv_rect, bezel="Mat_Black", note=""):
    """Round dial on the panel face: case, bezel ring, face, glass; needle on its own pivot node."""
    yf = BY - 0.006
    body = merge([
        mk.tube((cx, BY + 0.012, cz), (cx, yf + 0.001, cz), r * 1.04, 24, "Mat_Black"),
        mk.torus((cx, yf - 0.002, cz), (0, 1, 0), r * 1.04, r * 0.11, 28, 6, bezel),
        mk.disc((cx, yf, cz), (0, -1, 0), r, 32, "Mat_Dials", uv_rect),
        mk.disc((cx, yf - 0.009, cz), (0, -1, 0), r, 24, "Mat_Glass"),
    ])
    G.node(name, parent, "mesh", origin=(cx, yf, cz), mesh=body, keep_normals=True, lod=False,
           extras={"function": "not identified", "source": note} if note else {"function": "not identified"})
    c0 = math.radians(GENERIC_SCALE[0][1])
    d = (math.sin(c0), 0.0, math.cos(c0))
    yn = yf - 0.004
    o = (cx, yn, cz)
    side = (math.cos(c0), 0.0, -math.sin(c0))
    w = r * 0.05
    tip = mk.vadd(o, mk.vmul(d, r * 0.84))
    tail = mk.vadd(o, mk.vmul(d, -r * 0.22))
    nd = mk.Mesh("Mat_Needle_White")
    nd.v = [mk.vadd(tail, mk.vmul(side, w)), mk.vadd(tail, mk.vmul(side, -w)),
            mk.vadd(tip, mk.vmul(side, -w * 0.3)), mk.vadd(tip, mk.vmul(side, w * 0.3))]
    nd.face((0, 3, 2, 1))
    nd.add(mk.disc((cx, yn - 0.001, cz), (0, -1, 0), r * 0.10, 10, "Mat_Black"))
    G.node(name + "_Needle", name, origin=o, extras=_scale_extras("unidentified", "1", GENERIC_SCALE))
    G.node(name + "_Needle_Mesh", name + "_Needle", "mesh", origin=o, mesh=nd, keep_normals=True, lod=False)


def _panel_outline(s, z0, inset):
    side = []
    for k in range(9):
        z = z0 + (G.fus_zs(s) - 0.01 - z0) * k / 8
        side.append((G.fus_x_at(s, z) - inset, z))
    hw = side[-1][0]
    arch = [(hw * (1 - 2 * k / 14), G.fus_z_at(s, hw * (1 - 2 * k / 14), True) - inset) for k in range(1, 14)]
    return side + arch + [(-x, z) for x, z in reversed(side)]


def _structure():
    """Wooden box girder seen inside both cockpits: four longerons, vertical posts, cross-wire bracing
    [legend structure view: wooden longerons and posts, wire braced; post stations from the drawing]."""
    parts = []
    s_a, s_b = G.COWL_S1, 3.60
    for sx in (-1.0, 1.0):
        for upper in (True, False):
            pts = []
            for k in range(17):
                s = s_a + (s_b - s_a) * k / 16
                z = G.fus_zs(s) - 0.025 if upper else G.fus_zb(s) + G.fus_bc(s) + 0.025
                pts.append((sx * (G.fus_x_at(s, z) - 0.022), -s, z))
            for p, q in zip(pts, pts[1:]):
                parts.append(mk.obox(p, q, 0.025, 0.025, "Mat_Wood_Strut", up=(0, 0, 1)))
        posts = (1.60, 2.00, 2.66, 3.40)
        for s in posts:
            z0 = G.fus_zb(s) + G.fus_bc(s) + 0.025
            z1 = G.fus_zs(s) - 0.025
            parts.append(mk.obox((sx * (G.fus_x_at(s, z0) - 0.022), -s, z0), (sx * (G.fus_x_at(s, z1) - 0.022), -s, z1),
                                 0.022, 0.022, "Mat_Wood_Strut", up=(0, 1, 0)))
        for s0, s1 in zip(posts, posts[1:]):
            for a, b in (((s0, True), (s1, False)), ((s0, False), (s1, True))):
                pa = []
                for s, up in (a, b):
                    z = G.fus_zs(s) - 0.04 if up else G.fus_zb(s) + G.fus_bc(s) + 0.04
                    pa.append((sx * (G.fus_x_at(s, z) - 0.03), -s, z))
                parts.append(mk.tube(pa[0], pa[1], 0.0018, 4, "Mat_Steel", caps=False))
    inside_static("Cockpit_Structure", "Cockpit", merge(parts))


def _tank(name, t, extra):
    s0, s1, z0, z1, hw = t
    hw = min(hw, _clear_hw(s0, s1, z0, z1, 0.04))
    m = merge([mk.box((0.0, -(s0 + s1) / 2, (z0 + z1) / 2), (2 * hw, s1 - s0, z1 - z0), "Mat_Tank")] + extra)
    inside_static(name, "Cockpit", m)
    return 2 * hw * (s1 - s0) * (z1 - z0) * 1000.0


def _seat_pilot():
    """Bucket seat [legend 24: position; shape not visible: assumed plywood bucket], on legs to the lower tank."""
    prof = [(0.16, 0.05), (0.12, 0.02), (0.0, 0.0), (-0.11, 0.0), (-0.16, 0.03), (-0.19, 0.14),
            (-0.205, 0.30), (-0.21, 0.42)]

    def fn(s, t):
        u = t * (len(prof) - 1)
        i = min(int(u), len(prof) - 2)
        y = mk.lerp(prof[i][0], prof[i + 1][0], u - i) - SEAT_S
        z = mk.lerp(prof[i][1], prof[i + 1][1], u - i)
        sx = 2 * s - 1
        back = max(0.0, (t - 0.55) / 0.45)
        x = sx * (0.21 - 0.03 * back)
        z += 0.07 * abs(sx) ** 4 * (1 - back)
        y += 0.06 * abs(sx) ** 3 * back
        return (x, y, z + SEAT_Z)

    G.static("Seat_Pilot", "Cockpit_Pilot", mk.sheet(fn, 12, 21, "Mat_Wood_Ply"), mods=[("solidify", 0.008, None)])
    legs = [mk.box((0.0, -SEAT_S + 0.02, SEAT_Z + 0.03), (0.32, 0.26, 0.05), "Mat_Leather")]
    for sx in (-1.0, 1.0):
        for dy in (0.10, -0.10):
            legs.append(mk.obox((sx * 0.15, -SEAT_S + dy, TANK_LOWER[3] + 0.005), (sx * 0.15, -SEAT_S + dy, SEAT_Z),
                                0.025, 0.025, "Mat_Wood_Strut", up=(0, 1, 0)))
    inside_static("Seat_Pilot_Frame", "Cockpit_Pilot", merge(legs))
    # lap belt [not visible: assumed]
    belts = []
    for sx in (-1.0, 1.0):
        belts.append(mk.polytube([(sx * 0.20, -SEAT_S + 0.02, SEAT_Z + 0.06), (sx * 0.12, -SEAT_S + 0.14, SEAT_Z + 0.10),
                                  (sx * 0.03, -SEAT_S + 0.20, SEAT_Z + 0.12)], 0.010, 4, "Mat_Webbing"))
    belts.append(mk.box((0.0, -SEAT_S + 0.20, SEAT_Z + 0.12), (0.06, 0.02, 0.05), "Mat_Steel"))
    inside_static("Seat_Pilot_Belt", "Cockpit_Pilot", merge(belts))


def _stick():
    """Control stick [legend 21: position; grip and trigger not visible: assumed plain column, round grip,
    trigger lever for the Vickers]."""
    o = STICK_O
    G.pivot("Ctl_Stick", "Cockpit_Pilot", o, merge([
        mk.tube((-0.06, o[1], o[2] + 0.02), (0.06, o[1], o[2] + 0.02), 0.016, 10, "Mat_Steel"),
        mk.box((0.0, o[1], o[2] + 0.01), (0.05, 0.05, 0.03), "Mat_Steel_Dark"),
    ]), lod=False, extras={"control": {"axis": "X", "unit": "deg", "min": -20.0, "max": 20.0, "rest": 0.0,
                                       "detents": [], "positive": "stick_aft"}})
    top = (o[0], o[1], o[2] + STICK_LEN)
    col = merge([
        mk.tube((0.0, o[1], o[2] + 0.03), top, 0.014, 10, "Mat_Steel_Dark"),
        mk.sphere((0.0, top[1], top[2] + 0.02), 0.028, 12, 8, "Mat_Wood_Grip", scale=(1.0, 1.0, 1.5)),
    ])
    roll_axes = ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))  # local X = aircraft fore-aft
    G.pivot("Ctl_Stick_Roll", "Ctl_Stick", (0.0, o[1], o[2] + 0.03), col, hinge_axes=roll_axes, lod=False,
            extras={"control": {"axis": "X", "unit": "deg", "min": -18.0, "max": 18.0, "rest": 0.0,
                                "detents": [], "positive": "stick_right"}})
    bo = (0.0, top[1] + 0.03, top[2] - 0.01)
    btn = mk.obox(bo, (0.0, bo[1] + 0.012, bo[2] - 0.04), 0.010, 0.006, "Mat_Steel", up=(1, 0, 0))
    G.pivot("Btn_Trigger_Vickers", "Ctl_Stick_Roll", bo, btn, axes=roll_axes, lod=False, extras={
        "positions": [{"name": "released", "angle_deg": 0.0}, {"name": "pressed", "angle_deg": 20.0}],
        "axis": "Y", "unit": "deg", "kind": "trigger", "fires": "Gun_Vickers"})
    G.point("Pt_Hand_R", (0.0, top[1], top[2] + 0.02), parent="Cockpit_Pilot")


def _rudder_bar():
    """Rudder bar with pedals [legend 22: position; pedal shape assumed]."""
    rp = RUDDER_BAR
    bar = merge([
        mk.obox((-0.25, rp[1], rp[2]), (0.25, rp[1], rp[2]), 0.035, 0.025, "Mat_Wood_Strut"),
        mk.tube((0.0, rp[1], rp[2] - 0.02), (0.0, rp[1], rp[2] + 0.02), 0.016, 10, "Mat_Steel"),
    ])
    G.pivot("Ctl_Rudder_Bar", "Cockpit_Pilot", rp, bar, lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -25.0, "max": 25.0, "rest": 0.0, "detents": [],
        "positive": "right_foot_forward"}})
    for side, sx in (("L", -1.0), ("R", 1.0)):
        po = (sx * 0.20, rp[1], rp[2])
        pedal = merge([
            mk.box((po[0], po[1] - 0.02, po[2] + 0.06), (0.10, 0.012, 0.13), "Mat_Wood_Grip"),
            mk.torus((po[0], po[1] - 0.04, po[2] + 0.09), (0, 0, 1), 0.035, 0.005, 12, 4, "Mat_Leather"),
        ])
        G.pivot(f"Ctl_Pedal_{side}", "Ctl_Rudder_Bar", po, pedal, lod=False, extras={"control": {
            "axis": "X", "unit": "deg", "min": -20.0, "max": 20.0, "rest": 0.0, "detents": [],
            "kind": "follower", "positive": "toe_forward"}})
    inside_static("Rudder_Bar_Pedestal", "Cockpit_Pilot",
                  mk.tube((0.0, rp[1], FLOOR_Z + 0.006), (0.0, rp[1], rp[2] - 0.02), 0.018, 10, "Mat_Steel"))
    link = []
    for sx in (-1.0, 1.0):  # rudder cables aft along the floor [legend 10]
        link.append(mk.tube((sx * 0.24, rp[1], rp[2]), (sx * 0.30, -3.55, FLOOR_Z + 0.06), 0.002, 4, "Mat_Steel",
                            caps=False))
    link.append(mk.tube((0.0, STICK_O[1], FLOOR_Z + 0.025), (0.0, -2.45, FLOOR_Z + 0.025), 0.012, 8, "Mat_Steel"))
    inside_static("Control_Linkage", "Cockpit_Pilot", merge(link))


def _panel():
    """Instrument panel [photo; legend 17]: plywood board right of x -0.20, olive side panel left of it,
    eight dials, a quadrant, a slim cylinder, placard, a plate with two knobs, pipework and a black box."""
    uv = G.MUST["uv_dials"]
    s = -BY
    outline = _panel_outline(s, PANEL_Z0, 0.03)
    gun_hole = mk.box((0.0, BY, G.GUN_Z), (0.12, 0.10, 0.15), None)
    ply = _clip_x(outline, PANEL_SPLIT_X, True)
    olive = _clip_x(outline, PANEL_SPLIT_X, False)
    inside_static("Instrument_Panel", "Cockpit_Pilot",
                  mk.plate(ply, 0.012, "Mat_Wood_Ply", origin=(0.0, BY + 0.006, 0.0), u=(1, 0, 0), v=(0, 0, 1)),
                  mods=[("cut", gun_hole)])
    inside_static("Panel_Side_Port", "Cockpit_Pilot",
                  mk.plate(olive, 0.008, "Mat_Olive_Drab", origin=(0.0, BY + 0.008, 0.0), u=(1, 0, 0), v=(0, 0, 1)))

    P = "Cockpit_Pilot"
    blk, wht = uv["face_black"], uv["face_white"]
    _gauge("Instr_P_A", P, -0.154, 0.570, 0.019, blk, bezel="Mat_Steel", note="photo item 1, silver bezel")
    _gauge("Instr_P_B", P, -0.075, 0.512, 0.053, blk, note="photo item 2")
    _gauge("Instr_P_C", P, 0.137, 0.623, 0.038, blk, note="photo item 3")
    _gauge("Instr_P_D", P, 0.210, 0.520, 0.065, blk, note="photo item 4, the largest")
    _gauge("Instr_P_E", P, 0.339, 0.500, 0.038, blk, note="photo item 5, right edge, partly hidden")
    _gauge("Instr_P_F", P, 0.370, 0.436, 0.030, wht, note="photo item 5, white face below")
    _gauge("Instr_P_G", P, -0.158, 0.500, 0.027, blk, note="photo item 6")
    _gauge("Instr_P_H", P, -0.110, 0.405, 0.038, blk, note="photo item 8")

    # item 7: black slotted arc plate with a yellow strip under it [photo; function not identified]
    yq = BY - 0.004
    arc_o, arc_i = [], []
    for k in range(13):
        a = math.radians(-35.0 + 70.0 * k / 12)
        arc_o.append((-0.126 + 0.10 * math.sin(a), 0.395 + 0.10 * math.cos(a)))
        arc_i.append((-0.126 + 0.068 * math.sin(a), 0.395 + 0.068 * math.cos(a)))
    quad_pl = mk.plate(arc_o + list(reversed(arc_i)), 0.004, "Mat_Black", origin=(0.0, yq, 0.0),
                       u=(1, 0, 0), v=(0, 0, 1))
    strip = [(x, z - 0.012) for x, z in arc_i]
    strip_in = [(-0.126 + 0.058 * math.sin(math.radians(-35.0 + 70.0 * k / 12)),
                 0.395 + 0.058 * math.cos(math.radians(-35.0 + 70.0 * k / 12)) - 0.012) for k in range(13)]
    yellow = mk.plate(strip + list(reversed(strip_in)), 0.003, "Mat_Yellow", origin=(0.0, yq - 0.001, 0.0),
                      u=(1, 0, 0), v=(0, 0, 1))
    G.static("Panel_Quadrant", P, merge([quad_pl, yellow]), lod=False,
             extras={"function": "not identified", "source": "photo item 7"})

    # item 9: slim vertical silver cylinder with a knob [photo; assumed a hand pump, plunger pulls up]
    cx, cz0, cz1 = 0.14, 0.394, 0.47
    yc = BY - 0.022
    G.static("Panel_Cylinder", P, merge([
        mk.tube((cx, yc, cz0), (cx, yc, cz1), 0.012, 12, "Mat_Steel"),
        mk.box((cx, BY - 0.008, (cz0 + cz1) / 2), (0.016, 0.016, 0.03), "Mat_Steel"),
    ]), lod=False, extras={"function": "not identified (assumed hand pump)", "source": "photo item 9"})
    ko = (cx, yc, cz1)
    G.pivot("Ctl_Panel_Plunger", P, ko, merge([
        mk.tube(ko, (cx, yc, cz1 + 0.02), 0.004, 6, "Mat_Steel"),
        mk.sphere((cx, yc, cz1 + 0.028), 0.011, 10, 8, "Mat_Black")]), lod=False,
        extras={"control": {"axis": "Y", "unit": "m", "min": 0.0, "max": 0.06, "rest": 0.0, "detents": [],
                            "kind": "translation", "positive": "pull_up",
                            "function": "not identified (assumed hand pump)"}})

    # item 10: placard and, below it, a metal plate with two knobs [photo; function not identified]
    r = uv["placard"]
    yp = BY - 0.0008
    G.static("Placard_Panel", P, mk.quad(
        (0.055, yp, 0.297), (0.135, yp, 0.297), (0.135, yp, 0.331), (0.055, yp, 0.331),
        mat="Mat_Dials", uvs=((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))),
        keep_normals=True, lod=False, extras={"text": "not legible", "source": "photo item 10"})
    G.static("Panel_Knob_Plate", P, mk.box((0.095, BY - 0.002, 0.257), (0.115, 0.004, 0.06), "Mat_Steel"),
             lod=False, extras={"function": "not identified", "source": "photo item 10"})
    for k, kx in enumerate((0.068, 0.122)):
        o = (kx, BY - 0.004, 0.257)
        knob = merge([mk.tube(o, (kx, BY - 0.016, 0.257), 0.009, 12, "Mat_Black"),
                      mk.obox((kx, BY - 0.016, 0.249), (kx, BY - 0.016, 0.265), 0.006, 0.006, "Mat_Black",
                              up=(0, 1, 0))])
        G.pivot(f"Ctl_Panel_Knob_{k + 1}", P, o, knob, lod=False, extras={"control": {
            "axis": "Z", "unit": "deg", "min": -90.0, "max": 90.0, "rest": 0.0, "detents": [],
            "kind": "rotary", "positive": "clockwise_from_pilot",
            "function": "not identified (photo item 10)", "note": "range not visible: assumed"}})

    # item 11: black box low right with pipework [photo]
    G.static("Panel_Box", P, merge([
        mk.box((0.30, BY - 0.03, 0.265), (0.08, 0.05, 0.06), "Mat_Black"),
        mk.polytube([(0.27, BY - 0.03, 0.235), (0.26, BY - 0.06, 0.20), (0.24, BY - 0.07, 0.10)], 0.005, 6,
                    "Mat_Copper"),
        mk.polytube([(0.33, BY - 0.03, 0.235), (0.34, BY - 0.05, 0.18), (0.35, BY - 0.03, 0.06)], 0.005, 6,
                    "Mat_Copper"),
    ]), lod=False, extras={"function": "not identified", "source": "photo item 11"})

    # item 19: black bow-shaped tube crossing low in front of the panel, bracket at its top [photo]
    pts = []
    for k in range(13):
        t = k / 12
        x = mk.lerp(-0.21, 0.35, t)
        pts.append((x, -2.06, 0.32 + 0.09 * math.sin(math.pi * t)))
    G.static("Panel_Bow_Tube", P, merge([
        mk.polytube(pts, 0.009, 8, "Mat_Black"),
        mk.box((0.07, -2.02, 0.42), (0.03, 0.08, 0.02), "Mat_Black"),
    ]), lod=False, extras={"function": "not identified", "source": "photo item 19"})


def _throttle():
    """Throttle [legend 18: left side; photo: lever with a flat grip lower left]. Quadrant plate assumed."""
    P = "Cockpit_Pilot"
    qx = -(G.fus_x_at(THROTTLE_S, 0.21) - 0.05)
    qo = (qx, -THROTTLE_S, 0.21)
    inside_static("Throttle_Quadrant", P, merge([
        mk.plate([(0.10 * math.sin(math.radians(a)), 0.10 * math.cos(math.radians(a)))
                  for a in range(-40, 41, 10)] + [(0.0, -0.02)], 0.004, "Mat_Steel_Dark",
                 origin=(qx - 0.012, qo[1], qo[2]), u=(0, 1, 0), v=(0, 0, 1)),
        mk.tube((qx - 0.03, qo[1], qo[2]), (qx + 0.01, qo[1], qo[2]), 0.007, 8, "Mat_Steel"),
    ]))
    tip = (qx, qo[1], qo[2] + 0.15)
    lever = merge([
        mk.obox(qo, tip, 0.010, 0.005, "Mat_Steel", up=(1, 0, 0)),
        mk.box((tip[0], tip[1], tip[2] + 0.005), (0.012, 0.045, 0.02), "Mat_Black"),  # flat grip [photo]
    ])
    G.pivot("Ctl_Throttle", P, qo, lever, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -35.0, "max": 0.0, "rest": 0.0, "detents": [],
        "positive": "lever_aft_closes", "note": "direction not visible: assumed forward = open"}})
    G.point("Pt_Hand_L", tip, parent=P)


def _compass():
    """Compass [legend 16; en.wikipedia: on the centre line ahead of the pilot]: bowl on a cross bar between
    the upper longerons [mount assumed]."""
    P = "Cockpit_Pilot"
    cs = COMPASS
    zb = cs[2] - 0.05
    hw = G.fus_x_at(-cs[1], zb) - 0.03
    inside_static("Compass_Mount", P, merge([
        mk.obox((-hw, cs[1], zb), (hw, cs[1], zb), 0.025, 0.02, "Mat_Wood_Strut", up=(0, 0, 1)),
        mk.tube((0.0, cs[1], zb + 0.01), (0.0, cs[1], cs[2] - 0.035), 0.02, 12, "Mat_Black"),
    ]))
    bowl = merge([
        mk.tube((cs[0], cs[1], cs[2] - 0.035), (cs[0], cs[1], cs[2]), 0.050, 24, "Mat_Brass"),
        mk.disc((cs[0], cs[1], cs[2] + 0.001), (0, 0, 1), 0.044, 32, "Mat_Glass", up=(0, 1, 0)),
    ])
    G.node("Compass", P, "mesh", origin=cs, mesh=bowl, keep_normals=True, lod=False)
    card = mk.disc((cs[0], cs[1], cs[2] - 0.004), (0, 0, 1), 0.042, 32, "Mat_Dials", G.MUST["uv_dials"]["compass"],
                   up=(0, 1, 0))
    G.node("Compass_Card", "Compass", origin=cs, extras={"instrument": {
        "quantity": "magnetic_heading_deg", "unit": "deg", "axis": "Y", "wraps": True,
        "scale": [{"value": 0.0, "angle_deg": 0.0}, {"value": 90.0, "angle_deg": 90.0},
                  {"value": 180.0, "angle_deg": 180.0}, {"value": 270.0, "angle_deg": 270.0}]}})
    G.node("Compass_Card_Mesh", "Compass_Card", "mesh", origin=cs, mesh=card, keep_normals=True, lod=False)


def _vickers_handle():
    """Vickers cocking handle on the right of the receiver [photo: receiver with the loading handle]."""
    bx, by, bz = G.MUST["vickers_breech"]
    ho = (0.055, by + 0.06, G.GUN_Z)
    h = merge([mk.obox(ho, (ho[0] + 0.01, ho[1] - 0.08, ho[2] + 0.01), 0.010, 0.006, "Mat_Gun_Steel", up=(1, 0, 0)),
               mk.sphere((ho[0] + 0.01, ho[1] - 0.08, ho[2] + 0.01), 0.012, 8, 6, "Mat_Wood_Grip")])
    G.pivot("Ctl_Vickers_Cocking", "Cockpit_Pilot", ho, h, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": 70.0, "rest": 0.0, "detents": [],
        "kind": "cocking_handle", "gun": "Gun_Vickers", "positive": "handle_back"}})


def _coaming_windscreen():
    """Padded tan leather coaming round the pilot's opening [photo]; small flat windscreen ahead of it
    [whole-aircraft photo shows a small screen; shape assumed flat glass in a frame]; Aldis sight tube on the
    top deck ahead of the screen [web weight list; whole-aircraft photo: tube on the cowl top, verify]."""
    path = []
    for x, y in G.superellipse(G.PILOT_OPEN[0] - 0.012, G.PILOT_OPEN[1] + 0.012, G.PILOT_OPEN[2] + 0.012, 64, 2.6):
        path.append((x, y, G.fus_z_at(-y, x, True) + 0.010))
    path += path[:2]
    G.static("Coaming", "Exterior", mk.polytube(path, 0.024, 10, "Mat_Leather", caps=False))
    s_w = G.PILOT_OPEN[0] - 0.05
    w, h = 0.30, 0.16
    pts_lo, pts_hi = [], []
    for k in range(11):
        x = w / 2 * (-1 + 2 * k / 10)
        pts_lo.append((x, -s_w, G.fus_z_at(s_w, x, True) + 0.004))
        pts_hi.append((x, -s_w - h * math.tan(math.radians(25)), G.fus_zt(s_w) + h))
    glass = mk.loft([pts_lo, pts_hi], "Mat_Celluloid", closed=False)
    frame = merge([mk.polytube(pts_lo, 0.005, 6, "Mat_Steel_Dark"), mk.polytube(pts_hi, 0.005, 6, "Mat_Steel_Dark"),
                   mk.tube(pts_lo[0], pts_hi[0], 0.005, 6, "Mat_Steel_Dark"),
                   mk.tube(pts_lo[-1], pts_hi[-1], 0.005, 6, "Mat_Steel_Dark")])
    G.static("Windscreen", "Exterior", merge([glass, frame]), keep_normals=True,
             extras={"source": "not visible on the cockpit photo: shape assumed"})
    za = G.fus_zt(1.6) + 0.07
    G.static("Aldis_Sight", "Exterior", merge([
        mk.tube((0.0, -1.25, za), (0.0, -1.88, za), 0.024, 16, "Mat_Black"),
        mk.tube((0.0, -1.22, za), (0.0, -1.30, za), 0.030, 16, "Mat_Black"),
        mk.tube((0.0, -1.85, za), (0.0, -1.92, za), 0.028, 16, "Mat_Black"),
        mk.box((0.0, -1.40, (za + G.fus_zt(1.40)) / 2), (0.02, 0.03, za - G.fus_zt(1.40)), "Mat_Steel_Dark"),
        mk.box((0.0, -1.75, (za + G.fus_zt(1.75)) / 2), (0.02, 0.03, za - G.fus_zt(1.75)), "Mat_Steel_Dark"),
    ]), extras={"source": "web weight list (Aldis 0.8 kg); position verify"})


# ---- observer ---------------------------------------------------------------------------------
def _ring_z():
    return max(G.fus_zt(G.RING_S + G.RING_R * math.cos(math.radians(a))) for a in range(0, 360, 10)) + 0.035


def _scarff():
    """Scarff No. 2 ring [booklet b519729c drawings; web: ring 5.0 kg]: wooden base ring following the deck,
    rotating metal ring (Gun_Ring, azimuth), elevating arch across it, gun carrier (Gun_Lewis_Mount,
    elevation) and the Lewis with the 97-round drum and no cooling shroud [booklet b519729c Lewis drawing]."""
    O = "Cockpit_Observer"
    cs, R = G.RING_S, G.RING_R
    zr = _ring_z()
    n = 48
    rings = []
    for rr, top in ((R - 0.035, False), (R + 0.035, False), (R + 0.035, True), (R - 0.035, True)):
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            x, s = rr * math.sin(a), cs - rr * math.cos(a)
            ring.append((x, -s, zr - 0.012 if top else G.fus_z_at(s, x, True) - 0.01))
        rings.append(ring)
    rings.append(rings[0])
    G.static("Gun_Ring_Base", O, mk.loft(rings, "Mat_Wood_Strut"))
    c = (0.0, -cs, zr)
    ring_m = merge([
        mk.torus(c, (0, 0, 1), R, 0.016, 64, 8, "Mat_Steel_Dark"),
        mk.torus((0.0, -cs, zr - 0.006), (0, 0, 1), R, 0.012, 64, 6, "Mat_Steel"),
    ])
    # elevating arch across the ring (x), carrier at its crown [booklet b519729c; rise assumed]
    arch = []
    for k in range(17):
        a = math.pi * k / 16
        arch.append((R * math.cos(a), -cs, zr + ARCH_H * math.sin(a)))
    ring_m.add(mk.polytube(arch, 0.012, 8, "Mat_Steel_Dark"))
    for sx in (-1.0, 1.0):
        ring_m.add(mk.box((sx * R, -cs, zr + 0.01), (0.05, 0.06, 0.04), "Mat_Steel_Dark"))
    ring_m.add(mk.box((R * 0.72, -cs - 0.05, zr + 0.01), (0.03, 0.05, 0.05), "Mat_Steel"))  # locking lever box
    G.pivot("Gun_Ring", O, c, ring_m, extras={"control": {
        "axis": "Y", "unit": "deg", "min": 0.0, "max": 360.0, "rest": 0.0, "wraps": True, "detents": [],
        "kind": "gun_ring_azimuth", "positive": "ccw_from_above"}})

    po = (0.0, -cs, zr + ARCH_H + 0.04)
    carrier = merge([
        mk.box((0.0, po[1], po[2] - 0.03), (0.08, 0.10, 0.05), "Mat_Steel_Dark"),
        mk.tube((-0.05, po[1], po[2]), (0.05, po[1], po[2]), 0.012, 10, "Mat_Steel"),
    ])
    G.pivot("Gun_Lewis_Mount", "Gun_Ring", po, carrier, extras={"control": {
        "axis": "X", "unit": "deg", "min": -80.0, "max": 15.0, "rest": 0.0, "detents": [],
        "kind": "gun_elevation", "positive": "muzzle_down",
        "note": "gun stowed pointing aft; the carrier riding along the arch is simplified to a pivot at the crown"}})
    # Lewis pointing aft at rest (-Y); breech and spade grips forward towards the gunner's hands
    gz = po[2] + 0.04
    yb = po[1]
    lewis = [
        mk.box((0.0, yb, gz), (0.07, 0.34, 0.09), "Mat_Gun_Steel"),  # receiver
        mk.tube((0.0, yb - 0.17, gz + 0.01), (0.0, yb - 0.80, gz + 0.01), 0.012, 10, "Mat_Gun_Steel"),  # barrel
        mk.tube((0.0, yb - 0.17, gz - 0.025), (0.0, yb - 0.66, gz - 0.025), 0.014, 10, "Mat_Gun_Steel"),  # gas cyl
        mk.tube((0.0, yb - 0.78, gz + 0.01), (0.0, yb - 0.86, gz + 0.01), 0.020, 12, "Mat_Gun_Steel"),  # muzzle
        mk.tube((0.0, yb - 0.02, gz + 0.045), (0.0, yb - 0.02, gz + 0.045 + DRUM_T), DRUM_R, 32, "Mat_Black"),
        mk.tube((0.0, yb - 0.02, gz + 0.045 + DRUM_T), (0.0, yb - 0.02, gz + 0.06 + DRUM_T), 0.03, 12, "Mat_Black"),
        mk.box((0.0, yb + 0.19, gz - 0.01), (0.05, 0.06, 0.06), "Mat_Gun_Steel"),  # back plate
        mk.obox((0.0, yb + 0.21, gz - 0.02), (0.0, yb + 0.25, gz - 0.12), 0.03, 0.025, "Mat_Wood_Grip",
                up=(1, 0, 0)),  # spade grip
        mk.tube((0.0, yb - 0.10, gz + 0.06), (0.0, yb - 0.10, gz + 0.10), 0.004, 6, "Mat_Steel"),  # sight post
    ]
    G.static("Gun_Lewis", "Gun_Lewis_Mount", merge(lewis), extras={"source": "booklet b519729c, 97-round drum"})
    G.point("Pt_Muzzle_Lewis", (0.0, yb - 0.86, gz + 0.01), parent="Gun_Lewis_Mount")
    bo = (0.0, yb + 0.20, gz - 0.06)
    G.pivot("Btn_Trigger_Lewis", "Gun_Lewis_Mount", bo,
            mk.obox(bo, (0.0, bo[1] + 0.01, bo[2] - 0.03), 0.008, 0.005, "Mat_Steel", up=(1, 0, 0)),
            lod=False, extras={"positions": [{"name": "released", "angle_deg": 0.0},
                                             {"name": "pressed", "angle_deg": 20.0}],
                               "axis": "X", "unit": "deg", "kind": "trigger", "fires": "Gun_Lewis"})


def _observer_interior():
    O = "Cockpit_Observer"
    fh = _clear_hw(OBS_FLOOR_S[0], OBS_FLOOR_S[1], OBS_FLOOR_Z - 0.006, OBS_FLOOR_Z + 0.006, 0.01)
    inside_static("Floor_Observer", O, mk.box((0.0, -(OBS_FLOOR_S[0] + OBS_FLOOR_S[1]) / 2, OBS_FLOOR_Z),
                                                (2 * fh, OBS_FLOOR_S[1] - OBS_FLOOR_S[0], 0.012), "Mat_Wood_Ply"))
    # swivel seat [legend 20 "ruchomy fotel obserwatora"; booklet b519729c: verify]: post, round pan, low back
    so = (0.0, -OBS_SEAT_S, OBS_SEAT_Z)
    inside_static("Seat_Observer_Post", O, merge([
        mk.tube((0.0, so[1], OBS_FLOOR_Z + 0.006), (0.0, so[1], OBS_SEAT_Z - 0.03), 0.025, 12, "Mat_Steel_Dark"),
        mk.tube((0.0, so[1], OBS_FLOOR_Z + 0.006), (0.0, so[1], OBS_FLOOR_Z + 0.02), 0.09, 16, "Mat_Steel_Dark"),
    ]))
    seat = merge([
        mk.tube((0.0, so[1], OBS_SEAT_Z - 0.03), (0.0, so[1], OBS_SEAT_Z), 0.16, 24, "Mat_Wood_Ply"),
        mk.tube((0.0, so[1], OBS_SEAT_Z), (0.0, so[1], OBS_SEAT_Z + 0.03), 0.15, 24, "Mat_Leather"),
        mk.box((0.0, so[1] - 0.15, OBS_SEAT_Z + 0.10), (0.24, 0.02, 0.16), "Mat_Wood_Ply"),
    ])
    G.pivot("Seat_Observer", O, so, seat, lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -180.0, "max": 180.0, "rest": 0.0, "detents": [],
        "kind": "swivel_seat", "positive": "ccw_from_above"}})
    # ammunition drums on pegs on both inner walls [legend 19]
    drums = []
    for sx in (-1.0, 1.0):
        for s in DRUMS_S:
            z = 0.22
            xw = G.fus_x_at(s, z) - 0.03
            drums.append(mk.tube((sx * xw, -s, z), (sx * (xw - DRUM_T), -s, z), DRUM_R, 24, "Mat_Black"))
            drums.append(mk.tube((sx * (xw + 0.01), -s, z), (sx * (xw - DRUM_T - 0.01), -s, z), 0.012, 8, "Mat_Steel"))
    inside_static("Ammo_Drums", O, merge(drums))
    # tank cocks [legend 15: between the cockpits, under the pilot's seat back; handle shape assumed]
    for k, (name, x) in enumerate((("Ctl_Fuel_Cock_Lower", -0.12), ("Ctl_Fuel_Cock_Main", 0.12))):
        o = (x, -2.768, -0.15)
        h = merge([mk.tube(o, (x, -2.788, -0.15), 0.010, 10, "Mat_Brass"),
                   mk.obox((x, -2.788, -0.19), (x, -2.788, -0.11), 0.012, 0.006, "Mat_Brass", up=(0, 1, 0))])
        G.pivot(name, O, o, h, lod=False, extras={"control": {
            "axis": "Z", "unit": "deg", "min": 0.0, "max": 90.0, "rest": 0.0, "detents": [0.0, 90.0],
            "kind": "fuel_cock", "positive": "open", "note": "position legend 15 (between the cockpits); handle shape assumed"}})
    inside_static("Bulkhead_Seat", O, mk.box((0.0, -2.762, -0.11), (0.50, 0.012, 0.32), "Mat_Wood_Ply"))


def build_cockpit():
    G.node("Cockpit_Pilot", "Cockpit")
    G.node("Cockpit_Observer", "Cockpit")
    _structure()
    fh = _clear_hw(FLOOR_S[0], FLOOR_S[1], FLOOR_Z - 0.006, FLOOR_Z + 0.006, 0.01)
    inside_static("Floor_Pilot", "Cockpit_Pilot",
                  mk.box((0.0, -(FLOOR_S[0] + FLOOR_S[1]) / 2, FLOOR_Z), (2 * fh, FLOOR_S[1] - FLOOR_S[0], 0.012),
                         "Mat_Wood_Ply"))
    lit = _tank("Fuel_Tank_Main", TANK_MAIN, [
        mk.tube((0.0, -1.60, TANK_MAIN[3]), (0.0, -1.60, TANK_MAIN[3] + 0.03), 0.035, 16, "Mat_Brass"),  # filler
        mk.polytube([(0.15, -1.92, 0.08), (0.18, -2.20, 0.0), (0.18, -2.60, -0.12), (0.12, -2.76, -0.15)],
                    0.007, 6, "Mat_Copper"),
    ])
    lit += _tank("Fuel_Tank_Lower", TANK_LOWER, [
        mk.polytube([(-0.15, -2.70, -0.30), (-0.13, -2.74, -0.20), (-0.12, -2.76, -0.15)], 0.007, 6, "Mat_Copper"),
    ])
    G.MUST["tank_litres"] = lit
    _seat_pilot()
    _stick()
    _rudder_bar()
    _panel()
    _throttle()
    _compass()
    _vickers_handle()
    _coaming_windscreen()
    _scarff()
    _observer_interior()
