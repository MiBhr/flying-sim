"""Cockpits of the Albatros B.IIa: observer in front, pilot behind, dual controls.

Sources: booklet exploded view and colour sheets Ark.1 / Ark.2 / Ark.6 (parts 2-9: tank, column,
wheel, rudder bar, levers, instrument panel 6, seats 9a-9d, interior skins 1a-1k) and the photo of
the instrument panel (PAWA). The printed dial faces are too small to read: the dial scales below
are period-typical and marked "verify" in the README coverage table. Same frame as geom.py.
"""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import merge

# dial scales: (value, clock angle in degrees clockwise from 12 o'clock)
RPM_SCALE = [(0.0, -135.0), (1600.0, 135.0)]
ALT_SCALE = [(0.0, 0.0), (5000.0, 330.0)]
FUELP_SCALE = [(0.0, -120.0), (0.5, 120.0)]

FIREWALL_S = 1.28
BULKHEADS = (2.06, 2.44, 3.18)  # behind the observer, tank rear face / panel, behind the pilot
FLOOR_Z = -0.52
SEAT_Z = -0.24
TANK_S = (2.08, 2.42)
TANK_Z = (-0.30, 0.20)
BY = -2.44  # pilot-side face of the instrument panel 6 (on the tank's rear face)
SEAT_S = {"Front": 1.80, "Rear": 2.93}
COLUMN = {"Front": (0.0, -1.58, -0.51), "Rear": (0.0, -2.66, -0.51)}
RUDDER_BAR = {"Front": (0.0, -1.38, -0.46), "Rear": (0.0, -2.30, -0.46)}
COLUMN_LEN, COLUMN_RAKE = 0.62, 10.0  # m, deg aft from vertical
WHEEL_R = 0.16  # wooden rim, ~0.33 m across [P-PAWA cockpit photo]
WHEEL_TILT = 25.0  # deg: the wheel faces the pilot, its axis aft and this far above horizontal

INSIDE = []  # mesh nodes that build.py checks against the fuselage skin


def inside_static(name, mesh, **kw):
    G.static(name, "Cockpit", mesh, **kw)
    INSIDE.append(name)


def _clear_hw(s0, s1, z0, z1, margin):
    """Largest half width that stays inside the skin over a station range and height range."""
    hw = 9.0
    for k in range(9):
        s = s0 + (s1 - s0) * k / 8
        for z in (z0, z1):
            hw = min(hw, G.fus_x_at(s, z))
    return hw - margin


def _scale_extras(quantity, unit, scale, n=9):
    """Clock-angle scale -> extras.instrument (rotation about the dial normal, rest at scale[0])."""
    v0, c0 = scale[0]
    v1, c1 = scale[-1]
    pts = []
    for k in range(n):
        v = v0 + (v1 - v0) * k / (n - 1)
        c = c0 + (c1 - c0) * (v - v0) / (v1 - v0)
        pts.append({"value": round(v, 6), "angle_deg": round(-(c - c0), 6)})
    return {"instrument": {"quantity": quantity, "unit": unit, "axis": "Z", "wraps": False,
                           "scale": pts}}


def _gauge(name, cx, cz, r, uv_rect, scale, quantity, unit):
    yf = BY - 0.006
    body = merge([
        mk.tube((cx, BY + 0.012, cz), (cx, yf + 0.001, cz), r * 1.02, 24, "Mat_Black"),
        mk.torus((cx, yf - 0.002, cz), (0, 1, 0), r * 1.02, r * 0.10, 28, 6, "Mat_Brass"),
        mk.disc((cx, yf, cz), (0, -1, 0), r, 32, "Mat_Dials", uv_rect),
        mk.disc((cx, yf - 0.009, cz), (0, -1, 0), r, 24, "Mat_Glass"),
    ])
    G.node(name, "Cockpit", "mesh", origin=(cx, yf, cz), mesh=body, keep_normals=True, lod=False)
    c0 = math.radians(scale[0][1])
    d = (math.sin(c0), 0.0, math.cos(c0))
    yn = yf - 0.004
    o = (cx, yn, cz)
    side = (math.cos(c0), 0.0, -math.sin(c0))
    w = r * 0.045
    tip = mk.vadd(o, mk.vmul(d, r * 0.84))
    tail = mk.vadd(o, mk.vmul(d, -r * 0.22))
    nd = mk.Mesh("Mat_Needle_White")
    nd.v = [mk.vadd(tail, mk.vmul(side, w)), mk.vadd(tail, mk.vmul(side, -w)),
            mk.vadd(tip, mk.vmul(side, -w * 0.3)), mk.vadd(tip, mk.vmul(side, w * 0.3))]
    nd.face((0, 3, 2, 1))
    nd.add(mk.disc((cx, yn - 0.001, cz), (0, -1, 0), r * 0.10, 10, "Mat_Black"))
    G.node(name + "_Needle", name, origin=o, extras=_scale_extras(quantity, unit, scale))
    G.node(name + "_Needle_Mesh", name + "_Needle", "mesh", origin=o, mesh=nd, keep_normals=True,
           lod=False)


def _frame_ring(s, inset, r, mat):
    """Former: a tube following the skin section at station s, inset towards the centre."""
    ring = G.fus_ring(s, 32)
    zc = (G.fus_zt(s) + G.fus_zb(s)) / 2
    pts = []
    for x, y, z in ring:
        d = math.hypot(x, z - zc) or 1.0
        k = (d - inset) / d
        pts.append((x * k, y, zc + (z - zc) * k))
    return mk.polytube(pts + pts[:2], r, 6, mat, caps=False)


def _seat(s_pan):
    """Plywood bucket seat 9 (9a-9d) with a leather cushion."""
    prof = [(0.17, 0.050), (0.13, 0.022), (0.0, 0.0), (-0.12, 0.0), (-0.18, 0.03), (-0.21, 0.14),
            (-0.225, 0.30), (-0.23, 0.42)]

    def fn(s, t):
        u = t * (len(prof) - 1)
        i = min(int(u), len(prof) - 2)
        y = mk.lerp(prof[i][0], prof[i + 1][0], u - i) - s_pan
        z = mk.lerp(prof[i][1], prof[i + 1][1], u - i)
        sx = 2 * s - 1
        back = max(0.0, (t - 0.55) / 0.45)
        x = sx * (0.21 - 0.03 * back)
        z += 0.08 * abs(sx) ** 4 * (1 - back)
        y += 0.06 * abs(sx) ** 3 * back
        return (x, y, z + SEAT_Z)

    seat = mk.sheet(fn, 12, 21, "Mat_Wood_Ply")
    cushion = mk.box((0.0, -s_pan + 0.02, SEAT_Z + 0.03), (0.34, 0.28, 0.05), "Mat_Leather_Maroon")
    legs = []
    for sx in (-1.0, 1.0):
        for dy in (0.12, -0.10):
            legs.append(mk.box((sx * 0.17, -s_pan + dy, (SEAT_Z + FLOOR_Z) / 2),
                               (0.03, 0.03, SEAT_Z - FLOOR_Z), "Mat_Wood_Ply"))
    return seat, merge([cushion] + legs)


def _column(tag):
    """Control column 3 with the hand wheel 4 on top (dual: front and rear cockpit)."""
    p = COLUMN[tag]
    a = math.radians(COLUMN_RAKE)
    up = (0.0, -math.sin(a), math.cos(a))
    top = mk.vadd(p, mk.vmul(up, COLUMN_LEN))
    col = merge([
        mk.tube(p, top, 0.016, 10, "Mat_Wood_Ply"),
        mk.tube((-0.05, p[1], p[2]), (0.05, p[1], p[2]), 0.022, 10, "Mat_Steel"),
        mk.box(mk.vadd(p, (0, 0, -0.01)), (0.06, 0.05, 0.03), "Mat_Steel_Dark"),
    ])
    G.pivot(f"Ctl_Column_{tag}", "Cockpit", p, col, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -18.0, "max": 18.0, "rest": 0.0, "detents": [],
        "positive": "column_aft"}})
    # wheel frame (Ctl_Wheel_<tag>_Hinge): local +Y along the wheel's own axis, which faces the
    # pilot (P-PAWA cockpit photo: the wheel stands nearly upright in front of the panel), so the
    # wheel turns about that axis while the pivot itself keeps an identity rest rotation
    t = math.radians(WHEEL_TILT)
    w = (0.0, -math.cos(t), math.sin(t))
    x = (1.0, 0.0, 0.0)
    z = mk.vcross(x, w)
    axes = (x, w, z)
    hub = mk.vadd(top, mk.vmul(w, 0.02))
    wheel = merge([
        mk.torus(hub, w, WHEEL_R, 0.014, 36, 8, "Mat_Wood_Ply"),
        mk.tube(top, mk.vadd(hub, mk.vmul(w, 0.012)), 0.024, 12, "Mat_Steel"),
    ] + [mk.obox(hub, mk.vadd(hub, mk.vmul(d, WHEEL_R)), 0.016, 0.008, "Mat_Black", up=w)
         for d in (x, mk.vmul(x, -1.0), z, mk.vmul(z, -1.0))])
    G.pivot(f"Ctl_Wheel_{tag}", f"Ctl_Column_{tag}", top, wheel, hinge_axes=axes, lod=False,
            extras={"control": {"axis": "Y", "unit": "deg", "min": -90.0, "max": 90.0,
                                "rest": 0.0, "detents": [], "positive": "wheel_top_left"}})
    return top


def _rudder_bar(tag):
    rp = RUDDER_BAR[tag]
    bar = merge([
        mk.obox((-0.23, rp[1], rp[2]), (0.23, rp[1], rp[2]), 0.035, 0.022, "Mat_Wood_Ply"),
        mk.torus((-0.20, rp[1], rp[2] + 0.05), (1, 0, 0), 0.045, 0.005, 14, 6, "Mat_Steel"),
        mk.torus((0.20, rp[1], rp[2] + 0.05), (1, 0, 0), 0.045, 0.005, 14, 6, "Mat_Steel"),
        mk.tube((0.0, rp[1], rp[2] - 0.02), (0.0, rp[1], rp[2] + 0.02), 0.016, 10, "Mat_Steel"),
    ])
    G.pivot(f"Ctl_Rudder_Bar_{tag}", "Cockpit", rp, bar, lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -25.0, "max": 25.0, "rest": 0.0, "detents": [],
        "positive": "right_foot_forward"}})
    inside_static(f"Rudder_Bar_Pedestal_{tag}", mk.tube((0.0, rp[1], FLOOR_Z + 0.006),
                                                        (0.0, rp[1], rp[2] - 0.02), 0.02, 10,
                                                        "Mat_Steel"))


def build_cockpit():
    uv = G.MUST["uv_dials"]

    # --- wooden structure: longerons, formers, firewall, floor boards --------------------------
    parts = []
    for s in BULKHEADS:
        parts.append(_frame_ring(s, 0.030, 0.012, "Mat_Wood_Ply"))
    for sx in (-1.0, 1.0):
        for top in (True, False):
            pts = []
            for k in range(13):
                s = FIREWALL_S + (3.40 - FIREWALL_S) * k / 12
                zt, zb = G.fus_zt(s), G.fus_zb(s)
                z = zt - 0.05 if top else zb + 0.05
                pts.append((sx * (G.fus_x_at(s, z) - 0.03), -s, z))
            parts.append(mk.polytube(pts, 0.014, 6, "Mat_Wood_Ply"))
    inside_static("Cockpit_Structure", merge(parts))
    zt, zb = G.fus_zt(FIREWALL_S), G.fus_zb(FIREWALL_S)
    side = []
    for k in range(13):
        z = zb + 0.01 + (zt - zb - 0.02) * k / 12
        side.append((G.fus_x_at(FIREWALL_S, z) - 0.012, z))
    hw = side[-1][0]
    top = [(hw * (1 - 2 * k / 12), G.fus_z_at(FIREWALL_S, hw * (1 - 2 * k / 12), True) - 0.012)
           for k in range(1, 12)]  # up into the crowned deck
    outline = side + top + [(-x, z) for x, z in reversed(side)]
    inside_static("Firewall", mk.plate(outline, 0.008, "Mat_Metal_Grey",
                                       origin=(0, -FIREWALL_S - 0.006, 0), u=(1, 0, 0),
                                       v=(0, 0, 1)))
    floor = []
    for s0, s1 in ((1.32, 2.04), (2.10, 3.14)):
        fh = _clear_hw(s0, s1, FLOOR_Z - 0.006, FLOOR_Z + 0.006, 0.01)
        floor.append(mk.box((0.0, -(s0 + s1) / 2, FLOOR_Z), (2 * fh, s1 - s0, 0.012),
                            "Mat_Wood_Ply"))
    inside_static("Cockpit_Floor", merge(floor))

    # --- seats -----------------------------------------------------------------------------------
    for tag, s in SEAT_S.items():
        seat, rest = _seat(s)
        G.static(f"Seat_{tag}", "Cockpit", seat, mods=[("solidify", 0.006, None)])
        inside_static(f"Seat_{tag}_Cushion_Legs", rest)

    # --- main fuel tank 2 between the cockpits (132 l), the instrument panel 6 on its rear face --
    thw = _clear_hw(TANK_S[0], TANK_S[1], TANK_Z[0], TANK_Z[1], 0.04)
    tank = merge([
        mk.box((0.0, -(TANK_S[0] + TANK_S[1]) / 2, (TANK_Z[0] + TANK_Z[1]) / 2),
               (2 * thw, TANK_S[1] - TANK_S[0], TANK_Z[1] - TANK_Z[0]), "Mat_Brass"),
        mk.tube((0.12, -2.25, TANK_Z[1]), (0.12, -2.25, TANK_Z[1] + 0.03), 0.03, 12, "Mat_Steel"),
    ])
    inside_static("Fuel_Tank_Main", tank)
    G.MUST["tank_litres"] = (2 * thw) * (TANK_S[1] - TANK_S[0]) * (TANK_Z[1] - TANK_Z[0]) * 1000.0
    pw = min(thw, 0.30)
    # panel 6: a black board across the whole cockpit front, under the coaming [P-PAWA photo]
    pz0, pz1 = TANK_Z[0], G.fus_zt(-BY) - 0.03
    side = []
    for k in range(13):
        z = pz0 + (pz1 - pz0) * k / 12
        side.append((G.fus_x_at(-BY, z) - 0.03, z))
    outline = side + [(-xx, z) for xx, z in reversed(side)]
    inside_static("Instrument_Panel", mk.plate(outline, 0.012, "Mat_Black",
                                               origin=(0.0, BY + 0.006, 0.0), u=(1, 0, 0),
                                               v=(0, 0, 1)))
    _gauge("Instr_RPM_Rear", 0.0, 0.09, 0.050, uv["rpm"], RPM_SCALE, "engine_rpm", "1/min")
    _gauge("Instr_Altimeter_Rear", 0.15, 0.06, 0.042, uv["alt"], ALT_SCALE, "altitude_m", "m")
    _gauge("Instr_FuelPress_Rear", -0.15, 0.06, 0.034, uv["fuelp"], FUELP_SCALE,
           "fuel_tank_pressure_kgcm2", "kg/cm2")
    r = uv["placard"]
    yp = BY - 0.0008
    G.static("Placard_Data", "Cockpit", mk.quad(
        (-0.06, yp, -0.075), (0.06, yp, -0.075), (0.06, yp, -0.015), (-0.06, yp, -0.015),
        mat="Mat_Dials", uvs=((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))),
        keep_normals=True, lod=False)

    def rotary(name, cx, cz, rect, positions, handle):
        o = (cx, BY - 0.004, cz)
        plate = merge([
            mk.disc((cx, BY - 0.0012, cz), (0, -1, 0), 0.030, 24, "Mat_Dials", rect),
            mk.tube((cx, BY, cz), (cx, BY - 0.004, cz), 0.010, 10, "Mat_Brass"),
        ])
        G.static(name + "_Plate", "Cockpit", plate, keep_normals=True, lod=False)
        G.pivot(name, "Cockpit", o, handle(o), lod=False, extras={"positions": positions,
                                                                  "axis": "Z", "unit": "deg"})

    def mag_handle(o):
        return merge([
            mk.obox((o[0], o[1] - 0.004, o[2] - 0.008), (o[0], o[1] - 0.004, o[2] + 0.028), 0.009,
                    0.006, "Mat_Black", up=(0, 1, 0)),
            mk.tube(o, (o[0], o[1] - 0.008, o[2]), 0.009, 10, "Mat_Black"),
        ])

    def cock_handle(o):
        return merge([
            mk.tube((o[0], o[1] - 0.012, o[2] - 0.028), (o[0], o[1] - 0.012, o[2] + 0.028), 0.006, 8,
                    "Mat_Brass"),
            mk.tube(o, (o[0], o[1] - 0.014, o[2]), 0.008, 10, "Mat_Brass"),
        ])

    rotary("Sw_Magneto_Rear", -0.20, 0.13, uv["plate_magneto"], [
        {"name": "0", "angle_deg": 0.0}, {"name": "M1", "angle_deg": -45.0},
        {"name": "M2", "angle_deg": -90.0}, {"name": "2", "angle_deg": -135.0}], mag_handle)
    rotary("Knob_Fuel_Cock", 0.20, 0.13, uv["plate_fuel"], [
        {"name": "ZU", "angle_deg": 0.0}, {"name": "AUF", "angle_deg": -90.0}], cock_handle)

    # --- dual flight controls ---------------------------------------------------------------------
    top_r = _column("Rear")
    _column("Front")
    _rudder_bar("Rear")
    _rudder_bar("Front")
    cables = []
    for sx in (-1.0, 1.0):  # rudder bars coupled by cables, then aft to the rudder horn
        a, b = RUDDER_BAR["Front"], RUDDER_BAR["Rear"]
        cables.append(mk.tube((sx * 0.20, a[1], a[2]), (sx * 0.20, b[1], b[2]), 0.002, 4,
                              "Mat_Steel", caps=False))
    tt = merge([mk.tube((0.0, COLUMN["Front"][1], FLOOR_Z + 0.03),
                        (0.0, COLUMN["Rear"][1] - 0.10, FLOOR_Z + 0.03), 0.016, 10, "Mat_Steel")]
               + cables)
    inside_static("Control_Linkage", tt)

    # --- engine controls (pilot): throttle 5a on the port side, hand fuel pump 8, starting
    #     magneto crank 7 on the starboard side ----------------------------------------------------
    s_q = 2.70
    qx = -(G.fus_x_at(s_q, 0.0) - 0.06)
    qo = (qx, -s_q, 0.0)
    quad = merge([
        mk.plate([(0.07 * math.sin(math.radians(a)), 0.07 * math.cos(math.radians(a)))
                  for a in range(-70, 71, 14)] + [(0.0, -0.02)], 0.004, "Mat_Brass",
                 origin=(qx - 0.012, qo[1], qo[2]), u=(0, 1, 0), v=(0, 0, 1)),
        mk.tube((qx - 0.03, qo[1], qo[2]), (qx + 0.02, qo[1], qo[2]), 0.006, 8, "Mat_Steel"),
    ])
    inside_static("Throttle_Quadrant", quad)
    a = math.radians(25.0)
    ln = 0.15
    tip = (qx + 0.004, qo[1] - ln * math.sin(a), qo[2] + ln * math.cos(a))
    lever = merge([mk.obox((qx + 0.004, qo[1], qo[2]), tip, 0.012, 0.004, "Mat_Steel", up=(1, 0, 0)),
                   mk.sphere(tip, 0.016, 10, 8, "Mat_Black")])
    G.pivot("Ctl_Throttle", "Cockpit", (qx + 0.004, qo[1], qo[2]), lever, lod=False,
            extras={"control": {"axis": "X", "unit": "deg", "min": -50.0, "max": 0.0, "rest": 0.0,
                                "detents": [], "positive": "lever_aft_closes"}})
    G.point("Pt_Hand_L", tip, parent="Cockpit")
    G.point("Pt_Hand_R", (WHEEL_R * 0.9, top_r[1], top_r[2]), parent="Cockpit")

    px = G.fus_x_at(2.60, -0.20) - 0.06
    pump = merge([
        mk.tube((px, -2.50, -0.20), (px, -2.72, -0.20), 0.022, 12, "Mat_Brass"),
        mk.box((px + 0.02, -2.60, -0.20), (0.03, 0.04, 0.06), "Mat_Steel"),
    ])
    inside_static("Fuel_Pump_Body", pump)
    po = (px, -2.72, -0.20)
    plunger = merge([
        mk.tube((px, -2.68, -0.20), (px, -2.77, -0.20), 0.006, 8, "Mat_Steel"),
        mk.tube((px - 0.03, -2.77, -0.20), (px + 0.03, -2.77, -0.20), 0.011, 8, "Mat_Wood_Ply"),
    ])
    G.pivot("Ctl_Fuel_Pump", "Cockpit", po, plunger, lod=False, extras={"control": {
        "axis": "Z", "unit": "m", "min": 0.0, "max": 0.10, "rest": 0.0, "detents": [],
        "kind": "translation", "positive": "pull_aft"}})

    cx = G.fus_x_at(2.85, 0.0) - 0.05
    co = (cx, -2.85, 0.02)
    inside_static("Starter_Magneto_Body", merge([
        mk.box((cx + 0.015, -2.85, 0.02), (0.03, 0.10, 0.10), "Mat_Black"),
    ]))
    crank = merge([
        mk.tube((cx, -2.85, 0.02), (cx - 0.02, -2.85, 0.02), 0.008, 8, "Mat_Steel"),
        mk.obox((cx - 0.02, -2.85, 0.02), (cx - 0.02, -2.85, 0.10), 0.012, 0.006, "Mat_Steel",
                up=(1, 0, 0)),
        mk.tube((cx - 0.02, -2.85, 0.10), (cx - 0.05, -2.85, 0.10), 0.009, 8, "Mat_Wood_Ply"),
    ])
    G.pivot("Ctl_Starter_Magneto", "Cockpit", co, crank, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": 360.0, "rest": 0.0, "wraps": True,
        "kind": "crank", "positive": "clockwise_from_inboard"}})
