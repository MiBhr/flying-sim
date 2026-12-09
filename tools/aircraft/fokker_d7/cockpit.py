"""Cockpit of the Fokker D.VII: single seat behind the upper-wing cut-out.

Sources: booklet exploded view (steps 1-4, 7, 14, 15: floor + rudder bar 6/6a, stick 9/9a-9c,
compass 10/10a/10b, seat 12/12a with headrest 12b and harness 13/13a, seat frame X4-X6), colour
sheet Ark.2 (cockpit parts 6-13, 22-25, 28, 31-33), Luranc section F-F and the side-view frame
drawing ("zbiornik paliwa"). The printed dial faces are too small to read: the dial scales below
are period-typical and marked "verify" in the README coverage table. Same frame as geom.py.
"""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import merge

# dial scales: (value, clock angle in degrees clockwise from 12 o'clock)
RPM_SCALE = [(0.0, -135.0), (2000.0, 135.0)]
ALT_SCALE = [(0.0, 0.0), (8000.0, 330.0)]
FUELP_SCALE = [(0.0, -120.0), (0.5, 120.0)]
AIRP_SCALE = [(0.0, -120.0), (0.5, 120.0)]
CLOCK_SCALE = [(0.0, 0.0), (12.0, 360.0)]
COMPASS_CARD = [(0.0, 0.0), (360.0, 360.0)]

FIREWALL_S = 1.42  # behind the magnetos [plan frame drawing]
TANK_S = (1.78, 2.10)  # fuel tank 2/2a under the gun deck [plan frame drawing "zbiornik paliwa"]
TANK_Z = (0.08, 0.40)
BY = -2.34  # pilot-side face of the instrument panel 23
FLOOR_Z = -0.40
SEAT_S = 2.86  # seat pan centre
SEAT_Z = -0.20
STICK_O = (0.0, -2.52, -0.40)
STICK_LEN = 0.56
RUDDER_BAR = (0.0, -1.90, -0.33)
BULKHEADS = (1.90, 2.30, 3.20)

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


def _gauge(name, cx, cz, r, uv_rect, scale, quantity, unit, face_y=None, wraps=False):
    by = BY if face_y is None else face_y
    yf = by - 0.006
    body = merge([
        mk.tube((cx, by + 0.012, cz), (cx, yf + 0.001, cz), r * 1.02, 24, "Mat_Black"),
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
    G.node(name + "_Needle", name, origin=o, extras=_scale_extras(quantity, unit, scale, wraps=wraps))
    G.node(name + "_Needle_Mesh", name + "_Needle", "mesh", origin=o, mesh=nd, keep_normals=True,
           lod=False)


def _frame_ring(s, inset, r, mat):
    """Tube frame following the skin section at station s, inset towards the centre."""
    ring = G.fus_ring(s)
    zc = (G.fus_zs(s) + G.fus_zb(s)) / 2
    pts = []
    for x, y, z in ring:
        d = math.hypot(x, z - zc) or 1.0
        k = (d - inset) / d
        pts.append((x * k, y, zc + (z - zc) * k))
    return mk.polytube(pts + pts[:2], r, 6, mat, caps=False)


def _seat():
    """Seat 12/12a: aluminium bucket on the tube frame X4-X6, cushion; harness 13/13a."""
    prof = [(0.16, 0.05), (0.12, 0.02), (0.0, 0.0), (-0.11, 0.0), (-0.17, 0.03), (-0.20, 0.14),
            (-0.215, 0.30), (-0.22, 0.40)]

    def fn(s, t):
        u = t * (len(prof) - 1)
        i = min(int(u), len(prof) - 2)
        y = mk.lerp(prof[i][0], prof[i + 1][0], u - i) - SEAT_S
        z = mk.lerp(prof[i][1], prof[i + 1][1], u - i)
        sx = 2 * s - 1
        back = max(0.0, (t - 0.55) / 0.45)
        x = sx * (0.20 - 0.03 * back)
        z += 0.07 * abs(sx) ** 4 * (1 - back)
        y += 0.06 * abs(sx) ** 3 * back
        return (x, y, z + SEAT_Z)

    G.static("Seat", "Cockpit", mk.sheet(fn, 12, 21, "Mat_Seat_Alu"), mods=[("solidify", 0.004, None)])
    frame = [mk.box((0.0, -SEAT_S + 0.02, SEAT_Z + 0.03), (0.32, 0.26, 0.05), "Mat_Leather")]
    for sx in (-1.0, 1.0):
        for dy in (0.12, -0.12):
            frame.append(mk.tube((sx * 0.15, -SEAT_S + dy, FLOOR_Z + 0.01), (sx * 0.15, -SEAT_S + dy, SEAT_Z),
                                 0.010, 6, "Mat_Steel_Dark"))
        frame.append(mk.tube((sx * 0.15, -SEAT_S + 0.12, SEAT_Z), (sx * 0.15, -SEAT_S - 0.12, SEAT_Z),
                             0.010, 6, "Mat_Steel_Dark"))
    inside_static("Seat_Frame", merge(frame))
    # harness: lap belt and shoulder straps from the seat back
    belts = []
    for sx in (-1.0, 1.0):
        belts.append(mk.polytube([(sx * 0.19, -SEAT_S + 0.02, SEAT_Z + 0.06), (sx * 0.12, -SEAT_S + 0.14, SEAT_Z + 0.10),
                                  (sx * 0.03, -SEAT_S + 0.20, SEAT_Z + 0.12)], 0.010, 4, "Mat_Webbing"))
        belts.append(mk.polytube([(sx * 0.10, -SEAT_S - 0.20, SEAT_Z + 0.40), (sx * 0.10, -SEAT_S - 0.12, SEAT_Z + 0.46),
                                  (sx * 0.08, -SEAT_S - 0.02, SEAT_Z + 0.40), (sx * 0.06, -SEAT_S + 0.10, SEAT_Z + 0.25)],
                                 0.010, 4, "Mat_Webbing"))
    belts.append(mk.box((0.0, -SEAT_S + 0.20, SEAT_Z + 0.12), (0.06, 0.02, 0.05), "Mat_Steel"))
    inside_static("Seat_Harness", merge(belts))


def _stick():
    """Stick 9 / 9a-9c: column on a fore-aft pivot (pitch), roll pivot at the base, grip with the
    two gun triggers (booklet step 2)."""
    o = STICK_O
    G.pivot("Ctl_Stick", "Cockpit", o, merge([
        mk.tube((-0.06, o[1], o[2]), (0.06, o[1], o[2]), 0.016, 10, "Mat_Steel"),
        mk.box((0.0, o[1], o[2] - 0.01), (0.05, 0.05, 0.03), "Mat_Steel_Dark"),
    ]), lod=False, extras={"control": {"axis": "X", "unit": "deg", "min": -20.0, "max": 20.0, "rest": 0.0,
                                       "detents": [], "positive": "stick_aft"}})
    top = (o[0], o[1], o[2] + STICK_LEN)
    col = merge([
        mk.tube((0.0, o[1], o[2] + 0.01), top, 0.012, 10, "Mat_Steel"),
        mk.tube((0.0, o[1], o[2] + 0.01), (0.0, o[1], o[2] + 0.10), 0.018, 10, "Mat_Steel_Dark"),
    ])
    roll_axes = ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))  # local X = aircraft fore-aft
    G.pivot("Ctl_Stick_Roll", "Ctl_Stick", (0.0, o[1], o[2] + 0.01), col, hinge_axes=roll_axes, lod=False,
            extras={"control": {"axis": "X", "unit": "deg", "min": -18.0, "max": 18.0, "rest": 0.0,
                                "detents": [], "positive": "stick_right"}})
    # grip: a cross bar with two wooden handles and the trigger housing in the middle (9a-9c)
    gz = top[2]
    grip = merge([
        mk.obox((-0.075, top[1], gz), (0.075, top[1], gz), 0.022, 0.022, "Mat_Steel_Dark"),
        mk.tube((-0.11, top[1], gz), (-0.075, top[1], gz), 0.016, 10, "Mat_Wood_Grip"),
        mk.tube((0.075, top[1], gz), (0.11, top[1], gz), 0.016, 10, "Mat_Wood_Grip"),
        mk.box((0.0, top[1] + 0.005, gz + 0.03), (0.07, 0.05, 0.04), "Mat_Steel_Dark"),
    ])
    G.static("Stick_Grip", "Ctl_Stick_Roll", grip, lod=False)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        bo = (sx * 0.02, top[1] - 0.02, gz + 0.04)
        btn = merge([mk.obox((bo[0], bo[1], bo[2]), (bo[0], bo[1] - 0.012, bo[2] + 0.018), 0.012, 0.006,
                             "Mat_Brass", up=(1, 0, 0))])
        G.pivot(f"Btn_Trigger_{side}", "Ctl_Stick_Roll", bo, btn, axes=roll_axes, lod=False, extras={
            "positions": [{"name": "released", "angle_deg": 0.0}, {"name": "pressed", "angle_deg": 20.0}],
            "axis": "Y", "unit": "deg", "kind": "trigger", "fires": f"Gun_{side}"})
    G.point("Pt_Hand_R", (0.10, top[1], gz), parent="Cockpit")


def _rudder_bar():
    """Rudder bar 6a with the two pedals and toe straps on the floor 6 (step 1)."""
    rp = RUDDER_BAR
    bar = merge([
        mk.obox((-0.25, rp[1], rp[2]), (0.25, rp[1], rp[2]), 0.030, 0.022, "Mat_Steel_Dark"),
        mk.tube((0.0, rp[1], rp[2] - 0.02), (0.0, rp[1], rp[2] + 0.02), 0.016, 10, "Mat_Steel"),
    ])
    G.pivot("Ctl_Rudder_Bar", "Cockpit", rp, bar, lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -25.0, "max": 25.0, "rest": 0.0, "detents": [],
        "positive": "right_foot_forward"}})
    for side, sx in (("L", -1.0), ("R", 1.0)):
        po = (sx * 0.19, rp[1], rp[2])
        pedal = merge([
            mk.box((po[0], po[1] - 0.02, po[2] + 0.06), (0.10, 0.012, 0.13), "Mat_Wood_Grip"),
            mk.torus((po[0], po[1] - 0.04, po[2] + 0.09), (0, 0, 1), 0.035, 0.005, 12, 4, "Mat_Leather"),
        ])
        G.pivot(f"Ctl_Pedal_{side}", "Ctl_Rudder_Bar", po, pedal, lod=False, extras={"control": {
            "axis": "X", "unit": "deg", "min": -20.0, "max": 20.0, "rest": 0.0, "detents": [],
            "kind": "follower", "positive": "toe_forward"}})
    inside_static("Rudder_Bar_Pedestal", mk.tube((0.0, rp[1], FLOOR_Z + 0.006), (0.0, rp[1], rp[2] - 0.02),
                                                 0.018, 10, "Mat_Steel"))


def _lever(name, base, length, angle0, mat_knob, extras, width=0.010):
    """Lever pivoting about X at base; at rest it leans angle0 deg forward of vertical."""
    a = math.radians(angle0)
    tip = (base[0], base[1] + length * math.sin(a), base[2] + length * math.cos(a))
    m = merge([mk.obox(base, tip, width, 0.004, "Mat_Steel", up=(1, 0, 0)),
               mk.sphere(tip, 0.015, 10, 8, mat_knob)])
    G.pivot(name, "Cockpit", base, m, lod=False, extras={"control": extras})
    return tip


def build_cockpit():
    uv = G.MUST["uv_dials"]

    # --- steel-tube structure inside the cockpit, floor boards, firewall -----------------------
    parts = [_frame_ring(s, 0.025, 0.010, "Mat_Steel_Dark") for s in BULKHEADS]
    for sx in (-1.0, 1.0):
        for upper in (True, False):
            pts = []
            for k in range(13):
                s = FIREWALL_S + (3.40 - FIREWALL_S) * k / 12
                z = G.fus_zs(s) - 0.03 if upper else G.fus_zb(s) + G.fus_bc(s) + 0.03
                pts.append((sx * (G.fus_x_at(s, z) - 0.025), -s, z))
            parts.append(mk.polytube(pts, 0.012, 6, "Mat_Steel_Dark"))
        # diagonal tubes in the cockpit sides
        for s0, s1 in ((2.30, 2.75), (2.75, 3.20)):
            z0 = G.fus_zs(s0) - 0.03
            z1 = G.fus_zb(s1) + 0.03
            parts.append(mk.tube((sx * (G.fus_x_at(s0, z0) - 0.025), -s0, z0),
                                 (sx * (G.fus_x_at(s1, z1) - 0.025), -s1, z1), 0.008, 6, "Mat_Steel_Dark"))
    inside_static("Cockpit_Structure", merge(parts))
    side = []
    for k in range(11):
        z = G.fus_zb(FIREWALL_S) + G.fus_bc(FIREWALL_S) + 0.01 + (G.fus_zs(FIREWALL_S) - G.fus_zb(FIREWALL_S) - 0.02) * k / 10
        side.append((G.fus_x_at(FIREWALL_S, z) - 0.012, z))
    hw = side[-1][0]
    top = [(hw * (1 - 2 * k / 12), G.fus_z_at(FIREWALL_S, hw * (1 - 2 * k / 12), True) - 0.012)
           for k in range(1, 12)]
    outline = side + top + [(-x, z) for x, z in reversed(side)]
    inside_static("Firewall", mk.plate(outline, 0.006, "Mat_Metal_Inner",
                                       origin=(0, -FIREWALL_S - 0.004, 0), u=(1, 0, 0), v=(0, 0, 1)))
    fh = _clear_hw(1.80, 3.10, FLOOR_Z - 0.006, FLOOR_Z + 0.006, 0.01)
    inside_static("Cockpit_Floor", merge([mk.box((sx * fh / 2, -2.45, FLOOR_Z), (fh * 0.9, 1.30, 0.012),
                                                 "Mat_Wood_Ply") for sx in (-1.0, 1.0)]))

    # --- seat, headrest 12b, harness -------------------------------------------------------------
    _seat()
    hz = G.fus_zt(3.25)
    G.static("Headrest", "Exterior", merge([
        mk.sphere((0.0, -3.25, hz + 0.02), 0.11, 14, 8, "Mat_Leather", scale=(1.0, 0.8, 0.45)),
    ]))

    # --- fuel tank 2 / 2a under the gun deck (main + reserve, 66 l in all) ------------------------
    thw = _clear_hw(TANK_S[0], TANK_S[1], TANK_Z[0], TANK_Z[1], 0.04)
    tank = merge([
        mk.box((0.0, -(TANK_S[0] + TANK_S[1]) / 2, (TANK_Z[0] + TANK_Z[1]) / 2),
               (2 * thw, TANK_S[1] - TANK_S[0], TANK_Z[1] - TANK_Z[0]), "Mat_Brass"),
        mk.box((0.0, -TANK_S[0] - 0.14, (TANK_Z[0] + TANK_Z[1]) / 2), (2 * thw + 0.006, 0.01, TANK_Z[1] - TANK_Z[0] + 0.006),
               "Mat_Steel"),
        mk.polytube([(0.10, -TANK_S[1], TANK_Z[0] + 0.02), (0.12, -TANK_S[1] + 0.10, TANK_Z[0] - 0.08),
                     (0.15, -1.20, -0.02)], 0.007, 6, "Mat_Copper"),
    ])
    inside_static("Fuel_Tank", tank)
    vol = (2 * thw) * (TANK_S[1] - TANK_S[0]) * (TANK_Z[1] - TANK_Z[0]) * 1000.0
    G.MUST["tank_litres"] = vol

    # --- instrument panel 23 under the coaming, dials, switches -------------------------------
    pz0, pz1 = 0.10, G.fus_z_at(-BY, 0.0, True) - 0.02
    side = []
    for k in range(9):
        z = pz0 + (G.fus_zs(-BY) - 0.01 - pz0) * k / 8
        side.append((G.fus_x_at(-BY, z) - 0.03, z))
    hwp = side[-1][0]
    arch = [(hwp * (1 - 2 * k / 12), G.fus_z_at(-BY, hwp * (1 - 2 * k / 12), True) - 0.03) for k in range(1, 12)]
    outline = side + arch + [(-x, z) for x, z in reversed(side)]
    inside_static("Instrument_Panel", mk.plate(outline, 0.012, "Mat_Wood_Ply",
                                               origin=(0.0, BY + 0.006, 0.0), u=(1, 0, 0), v=(0, 0, 1)))
    _gauge("Instr_RPM", 0.0, 0.40, 0.045, uv["rpm"], RPM_SCALE, "engine_rpm", "1/min")
    _gauge("Instr_Altimeter", 0.14, 0.33, 0.040, uv["alt"], ALT_SCALE, "altitude_m", "m")
    _gauge("Instr_Clock", -0.14, 0.33, 0.032, uv["clock"], CLOCK_SCALE, "time_h", "h", wraps=True)
    _gauge("Gauge_Fuel_Pressure", -0.20, 0.20, 0.030, uv["fuelp"], FUELP_SCALE,
           "fuel_tank_pressure_kgcm2", "kg/cm2")
    _gauge("Gauge_Air_Pressure", 0.20, 0.20, 0.030, uv["airp"], AIRP_SCALE, "air_pump_pressure_kgcm2", "kg/cm2")
    r = uv["placard"]
    yp = BY - 0.0008
    G.static("Placard_Data", "Cockpit", mk.quad(
        (-0.07, yp, 0.15), (0.07, yp, 0.15), (0.07, yp, 0.21), (-0.07, yp, 0.21),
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

    rotary("Sw_Magneto", -0.22, 0.30, uv["plate_magneto"], [
        {"name": "0", "angle_deg": 0.0}, {"name": "M1", "angle_deg": -45.0},
        {"name": "M2", "angle_deg": -90.0}, {"name": "2", "angle_deg": -135.0}], mag_handle)
    rotary("Knob_Fuel_Cock", 0.22, 0.30, uv["plate_fuel"], [
        {"name": "ZU", "angle_deg": 0.0}, {"name": "AUF", "angle_deg": -90.0},
        {"name": "RES", "angle_deg": -180.0}], cock_handle)
    # radiator shutter control: a pull knob under the panel, linked to the shutter slats
    ko = (0.0, BY - 0.006, 0.13)
    G.pivot("Ctl_Radiator_Shutter", "Cockpit", ko, merge([
        mk.tube(ko, (0.0, BY - 0.03, 0.13), 0.004, 6, "Mat_Steel"),
        mk.sphere((0.0, BY - 0.035, 0.13), 0.012, 10, 8, "Mat_Black")]), lod=False,
        extras={"control": {"axis": "Z", "unit": "m", "min": 0.0, "max": 0.06, "rest": 0.0, "detents": [],
                            "kind": "translation", "positive": "pull_aft_opens",
                            "drives": [f"Radiator_Shutter_{k + 1}" for k in range(8)]}})

    # --- compass 10 / 10a / 10b on its stand on the floor ahead of the stick (step 3) ------------
    cs = (0.0, -2.30, -0.24)
    inside_static("Compass_Stand", merge([
        mk.tube((0.0, cs[1], FLOOR_Z + 0.006), (0.0, cs[1], cs[2] - 0.035), 0.012, 8, "Mat_Steel_Dark"),
        mk.tube((-0.04, cs[1], FLOOR_Z + 0.008), (0.04, cs[1], FLOOR_Z + 0.008), 0.008, 6, "Mat_Steel_Dark"),
    ]))
    bowl = merge([
        mk.tube((cs[0], cs[1], cs[2] - 0.035), (cs[0], cs[1], cs[2]), 0.050, 24, "Mat_Brass"),
        mk.disc((cs[0], cs[1], cs[2] + 0.001), (0, 0, 1), 0.044, 32, "Mat_Glass", up=(0, 1, 0)),
    ])
    G.node("Compass", "Cockpit", "mesh", origin=cs, mesh=bowl, keep_normals=True, lod=False)
    card = mk.disc((cs[0], cs[1], cs[2] - 0.004), (0, 0, 1), 0.042, 32, "Mat_Dials", uv["compass"], up=(0, 1, 0))
    G.node("Compass_Card", "Compass", origin=cs, extras={"instrument": {
        "quantity": "magnetic_heading_deg", "unit": "deg", "axis": "Z", "wraps": True,
        "scale": [{"value": 0.0, "angle_deg": 0.0}, {"value": 90.0, "angle_deg": 90.0},
                  {"value": 180.0, "angle_deg": 180.0}, {"value": 270.0, "angle_deg": 270.0}]}})
    G.node("Compass_Card_Mesh", "Compass_Card", "mesh", origin=cs, mesh=card, keep_normals=True, lod=False)

    # --- flight controls -----------------------------------------------------------------------
    _stick()
    _rudder_bar()
    link = [mk.tube((0.0, STICK_O[1], FLOOR_Z + 0.03), (0.0, -3.40, FLOOR_Z + 0.03), 0.012, 8, "Mat_Steel")]
    for sx in (-1.0, 1.0):
        link.append(mk.tube((sx * 0.22, RUDDER_BAR[1], RUDDER_BAR[2]), (sx * 0.22, -3.40, FLOOR_Z + 0.10),
                            0.0018, 4, "Mat_Steel", caps=False))
    inside_static("Control_Linkage", merge(link))

    # --- engine controls on the port side: throttle 7 and spark advance 7a on one quadrant -------
    s_q = 2.55
    qx = -(G.fus_x_at(s_q, 0.10) - 0.07)
    qo = (qx, -s_q, 0.10)
    inside_static("Throttle_Quadrant", merge([
        mk.plate([(0.08 * math.sin(math.radians(a)), 0.08 * math.cos(math.radians(a)))
                  for a in range(-60, 61, 12)] + [(0.0, -0.02)], 0.004, "Mat_Brass",
                 origin=(qx - 0.014, qo[1], qo[2]), u=(0, 1, 0), v=(0, 0, 1)),
        mk.tube((qx - 0.035, qo[1], qo[2]), (qx + 0.03, qo[1], qo[2]), 0.006, 8, "Mat_Steel"),
        mk.box((qx - 0.05, qo[1], qo[2] - 0.02), (0.02, 0.05, 0.05), "Mat_Steel_Dark"),
    ]))
    tip = _lever("Ctl_Throttle", (qx - 0.006, qo[1], qo[2]), 0.16, 25.0, "Mat_Black",
                 {"axis": "X", "unit": "deg", "min": -50.0, "max": 0.0, "rest": 0.0, "detents": [],
                  "positive": "lever_aft_closes"})
    _lever("Ctl_Spark", (qx + 0.014, qo[1], qo[2]), 0.12, 10.0, "Mat_Brass",
           {"axis": "X", "unit": "deg", "min": -30.0, "max": 0.0, "rest": 0.0, "detents": [],
            "positive": "lever_aft_retards"}, width=0.008)
    G.point("Pt_Hand_L", tip, parent="Cockpit")

    # --- hand air pump 8 for the tank pressure, starboard side -----------------------------------
    px = G.fus_x_at(2.62, -0.05) - 0.06
    inside_static("Pump_Body", merge([
        mk.tube((px, -2.50, -0.05), (px, -2.70, -0.05), 0.020, 12, "Mat_Brass"),
        mk.box((px + 0.02, -2.60, -0.05), (0.03, 0.04, 0.05), "Mat_Steel"),
        mk.polytube([(px, -2.50, -0.05), (px - 0.02, -2.30, 0.0), (0.05, -2.14, 0.10)], 0.004, 5, "Mat_Copper"),
    ]))
    po = (px, -2.70, -0.05)
    G.pivot("Ctl_Pump", "Cockpit", po, merge([
        mk.tube((px, -2.66, -0.05), (px, -2.75, -0.05), 0.005, 8, "Mat_Steel"),
        mk.tube((px - 0.03, -2.75, -0.05), (px + 0.03, -2.75, -0.05), 0.010, 8, "Mat_Wood_Grip"),
    ]), lod=False, extras={"control": {"axis": "Z", "unit": "m", "min": 0.0, "max": 0.09, "rest": 0.0,
                                       "detents": [], "kind": "translation", "positive": "pull_aft"}})

    # --- hand starting magneto 11 / 11a / 11b, starboard side ----------------------------------
    cx = G.fus_x_at(2.95, 0.05) - 0.05
    co = (cx, -2.95, 0.05)
    inside_static("Starter_Magneto_Body", mk.box((cx + 0.015, -2.95, 0.05), (0.03, 0.09, 0.09), "Mat_Black"))
    G.pivot("Ctl_Starter_Magneto", "Cockpit", co, merge([
        mk.tube(co, (cx - 0.02, -2.95, 0.05), 0.007, 8, "Mat_Steel"),
        mk.obox((cx - 0.02, -2.95, 0.05), (cx - 0.02, -2.95, 0.12), 0.012, 0.006, "Mat_Steel", up=(1, 0, 0)),
        mk.tube((cx - 0.02, -2.95, 0.12), (cx - 0.05, -2.95, 0.12), 0.009, 8, "Mat_Wood_Grip"),
    ]), lod=False, extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 360.0, "rest": 0.0,
                                       "wraps": True, "kind": "crank", "positive": "clockwise_from_inboard"}})

    # --- gun cocking handles (51) on the right of each receiver, reached over the panel ---------
    for side, sx in (("L", -1.0), ("R", 1.0)):
        gx = sx * G.GUN_X
        ho = (gx + 0.055, -2.36, G.GUN_Z + 0.01)
        h = merge([mk.obox(ho, (ho[0], ho[1] + 0.07, ho[2] + 0.02), 0.010, 0.006, "Mat_Gun_Steel", up=(1, 0, 0)),
                   mk.sphere((ho[0], ho[1] + 0.07, ho[2] + 0.02), 0.012, 8, 6, "Mat_Wood_Grip")])
        G.pivot(f"Ctl_Cocking_{side}", "Cockpit", ho, h, lod=False, extras={"control": {
            "axis": "X", "unit": "deg", "min": 0.0, "max": 70.0, "rest": 0.0, "detents": [],
            "kind": "cocking_handle", "gun": f"Gun_{side}", "positive": "handle_back"}})

    # --- coaming 33 / 33a (padded rim) and windshield 31 / 31a / 31b ----------------------------
    path = []
    for x, y in G._superellipse(G.COCKPIT[0] - 0.012, G.COCKPIT[1] + 0.012, G.COCKPIT[2] + 0.012, 64, G.COCKPIT_E):
        path.append((x, y, G.fus_z_at(-y, x, True) + 0.010))
    path += path[:2]
    G.static("Coaming", "Exterior", mk.polytube(path, 0.022, 10, "Mat_Leather", caps=False))
    # small screen between the two receivers, just ahead of the rear sights [booklet 31]
    s_w = 2.22
    w, h = 0.14, 0.11
    pts_lo, pts_hi = [], []
    for k in range(11):
        x = w / 2 * (-1 + 2 * k / 10)
        yb = -s_w + 0.05 * (1 - (2 * x / w) ** 2)
        pts_lo.append((x, yb, G.fus_z_at(s_w, x, True) + 0.004))
        pts_hi.append((x * 0.9, yb - h * math.tan(math.radians(30)), G.fus_zt(s_w) + h))
    glass = mk.loft([pts_lo, pts_hi], "Mat_Celluloid", closed=False)
    frame = merge([mk.polytube(pts_lo, 0.005, 6, "Mat_Steel_Dark"), mk.polytube(pts_hi, 0.004, 6, "Mat_Steel_Dark"),
                   mk.tube(pts_lo[0], pts_hi[0], 0.004, 6, "Mat_Steel_Dark"),
                   mk.tube(pts_lo[-1], pts_hi[-1], 0.004, 6, "Mat_Steel_Dark")])
    G.static("Windshield", "Exterior", merge([glass, frame]), keep_normals=True)
