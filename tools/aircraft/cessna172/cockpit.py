"""Cabin of the Cessna 172S Skyhawk SP: floor, seats, yokes, pedals, steam-gauge panel, avionics
stack, switch panel, engine controls and trim, fuel tanks and baggage area.

Sources: POH 172SPHAUS-00 section 7 (panel item list; the Nav III manual shows a G1000 panel, the
layout below the instruments is the same), Commons panel photos listed in reference_sources.tsv.
The printed dial faces are redrawn: scales follow the POH markings (ASI arcs: white 40-85, green
48-129, yellow 129-163, red 163 KIAS; tachometer green 2100-2400... marked "verify" in the README).
Same frame as geom.py (y = -arm, z above the ground).
"""

import math

import geom as G
import geom_body as B
from lib import meshkit as mk
from lib.meshkit import merge

PX = -0.26  # pilot seat centre (left seat)
BY = -0.44  # instrument panel face (arm 0.44)
SEAT_ARM = 0.96
FLOOR_Z = 0.63
SEAT_Z = 0.86
YOKE_ARM = 0.60
YOKE_Z = 1.15
WHEEL_R = 0.175
INSIDE = []
EQUIP = []
LAMPS = []

# dial scales: ([(value, clock angle deg)...], quantity, unit); clock angle clockwise from 12 o'clock
SCALES = {
    "asi": ([(0.0, -170.0), (200.0, 170.0)], "airspeed_kt", "kt"),
    "alt": ([(0.0, 0.0), (10000.0, 3600.0)], "altitude_ft", "ft"),
    "vsi": ([(-2000.0, -250.0), (0.0, -90.0), (2000.0, 70.0)], "vertical_speed_fpm", "ft/min"),
    "turn": ([(-1.0, -22.0), (1.0, 22.0)], "turn_rate_std", "1"),
    "rpm": ([(0.0, -140.0), (3500.0, 140.0)], "engine_rpm", "1/min"),
    "oilt": ([(100.0, -100.0), (250.0, 100.0)], "oil_temperature_f", "F"),
    "oilp": ([(0.0, -100.0), (120.0, 100.0)], "oil_pressure_psi", "psi"),
    "fuel": ([(0.0, -75.0), (28.0, 75.0)], "fuel_contents_gal", "gal"),
    "egt": ([(1000.0, -100.0), (1600.0, 100.0)], "egt_f", "F"),
}


def inside_static(name, mesh, parent="Cockpit", **kw):
    G.static(name, parent, mesh, **kw)
    INSIDE.append(name)
    return name


def hw_at(arm, z0, z1, margin=0.03):
    hw = 9.0
    for k in range(9):
        a = arm if not isinstance(arm, tuple) else arm[0] + (arm[1] - arm[0]) * k / 8
        for j in range(5):
            hw = min(hw, B.fus_x_at(a, z0 + (z1 - z0) * j / 4))
    return hw - margin


def _scale_extras(key, n=9):
    sc, quantity, unit = SCALES[key]
    pts = []
    v0, c0 = sc[0]
    v1, c1 = sc[-1]
    for k in range(n):
        v = v0 + (v1 - v0) * k / (n - 1)
        for (va, ca), (vb, cb) in zip(sc, sc[1:]):
            if v <= vb + 1e-9:
                c = ca + (cb - ca) * (v - va) / (vb - va)
                break
        pts.append({"value": round(v, 6), "angle_deg": round(-(c - c0), 6)})
    return {"instrument": {"quantity": quantity, "unit": unit, "axis": "Z", "wraps": False,
                           "scale": pts}}


def _gauge(name, key, cx, cz, r, card=False, uv_key=None, by=BY):
    uv = G.MUST["uv_dials"][uv_key or key]
    yf = by - 0.006
    body = merge([
        mk.tube((cx, by + 0.04, cz), (cx, yf + 0.001, cz), r * 1.05, 24, "Mat_Black"),
        mk.torus((cx, yf - 0.002, cz), (0, 1, 0), r * 1.05, r * 0.07, 28, 6, "Mat_Steel_Dark"),
        mk.disc((cx, yf, cz), (0, -1, 0), r, 32, "Mat_Dials", uv),
        mk.disc((cx, yf - 0.009, cz), (0, -1, 0), r, 24, "Mat_Glass"),
    ])
    G.node(name, "Cockpit", "mesh", origin=(cx, yf, cz), mesh=body, keep_normals=True, lod=False)
    o = (cx, yf - 0.004, cz)
    if card:
        nd = mk.disc((cx, yf - 0.003, cz), (0, -1, 0), r * 0.92, 32, "Mat_Dials", uv)
        nd.add(mk.box((cx, yf - 0.006, cz + r * 0.8), (0.004, 0.002, r * 0.3), "Mat_Needle_White"))
        G.node(name + "_Card", name, origin=o, extras={"instrument": {
            "quantity": "heading_deg", "unit": "deg", "axis": "Z", "wraps": True,
            "scale": [{"value": 0.0, "angle_deg": 0.0}, {"value": 180.0, "angle_deg": -180.0},
                      {"value": 359.0, "angle_deg": -359.0}]}})
        G.node(name + "_Card_Mesh", name + "_Card", "mesh", origin=o, mesh=nd, keep_normals=True,
               lod=False)
        return
    c0 = math.radians(SCALES[key][0][0][1])
    d = (math.sin(c0), 0.0, math.cos(c0))
    side = (math.cos(c0), 0.0, -math.sin(c0))
    w = r * 0.05
    tip = mk.vadd(o, mk.vmul(d, r * 0.84))
    tail = mk.vadd(o, mk.vmul(d, -r * 0.20))
    nd = mk.Mesh("Mat_Needle_White")
    nd.v = [mk.vadd(tail, mk.vmul(side, w)), mk.vadd(tail, mk.vmul(side, -w)),
            mk.vadd(tip, mk.vmul(side, -w * 0.3)), mk.vadd(tip, mk.vmul(side, w * 0.3))]
    nd.face((0, 3, 2, 1))
    nd.add(mk.disc((cx, o[1] - 0.001, cz), (0, -1, 0), r * 0.10, 10, "Mat_Black"))
    G.node(name + "_Needle", name, origin=o, extras=_scale_extras(key))
    G.node(name + "_Needle_Mesh", name + "_Needle", "mesh", origin=o, mesh=nd, keep_normals=True,
           lod=False)


def _static_dial(name, key, cx, cz, r):
    uv = G.MUST["uv_dials"][key]
    yf = BY - 0.006
    body = merge([
        mk.tube((cx, BY + 0.04, cz), (cx, yf + 0.001, cz), r * 1.05, 24, "Mat_Black"),
        mk.torus((cx, yf - 0.002, cz), (0, 1, 0), r * 1.05, r * 0.07, 28, 6, "Mat_Steel_Dark"),
        mk.disc((cx, yf, cz), (0, -1, 0), r, 32, "Mat_Dials", uv),
        mk.disc((cx, yf - 0.009, cz), (0, -1, 0), r, 24, "Mat_Glass"),
    ])
    G.node(name, "Cockpit", "mesh", origin=(cx, yf, cz), mesh=body, keep_normals=True, lod=False)


def _seat(name, x, arm, back_tilt=12.0):
    a = math.radians(back_tilt)
    parts = [
        mk.box((x, -arm, SEAT_Z - 0.03), (0.40, 0.44, 0.10), "Mat_Seat"),
        mk.obox((x, -arm - 0.22, SEAT_Z + 0.02), (x, -arm - 0.22 - 0.50 * math.sin(a),
                                                  SEAT_Z + 0.02 + 0.50 * math.cos(a)), 0.40, 0.10,
                "Mat_Seat", up=(0, -1, 0)),
        mk.obox((x, -arm - 0.22 - 0.50 * math.sin(a), SEAT_Z + 0.52 * math.cos(a)),
                (x, -arm - 0.22 - 0.60 * math.sin(a), SEAT_Z + 0.62 * math.cos(a)), 0.30, 0.10,
                "Mat_Seat", up=(0, -1, 0)),  # head rest
        mk.tube((x - 0.12, -arm, SEAT_Z - 0.08), (x - 0.12, -arm, FLOOR_Z + 0.03), 0.015, 8,
                "Mat_Steel_Dark"),
        mk.tube((x + 0.12, -arm, SEAT_Z - 0.08), (x + 0.12, -arm, FLOOR_Z + 0.03), 0.015, 8,
                "Mat_Steel_Dark"),
    ]
    inside_static(name, merge(parts))
    EQUIP.append(name)


def _push_knob(name, x, z, arm0, mat, rng=(0.0, 40.0)):
    """Push-pull control seen as a rod pivoting at its back end (visual approximation)."""
    o = (x, -arm0, z)
    m = merge([mk.tube(o, (x, -arm0 + 0.07, z), 0.005, 6, "Mat_Steel"),
               mk.tube((x, -arm0 + 0.07, z), (x, -arm0 + 0.10, z), 0.014, 10, mat)])
    G.pivot(name, "Cockpit", o, m, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": rng[0], "max": rng[1], "rest": 0.0, "detents": [],
        "positive": "knob_aft_closes"}})


def _rocker(name, x, z, positions=("OFF", "ON")):
    o = (x, BY - 0.004, z)
    m = merge([mk.box((x, BY - 0.004, z), (0.016, 0.006, 0.026), "Mat_Black"),
               mk.box((x, BY - 0.009, z + 0.004), (0.014, 0.006, 0.016), "Mat_Needle_White")])
    G.pivot(name, "Cockpit", o, m, lod=False, extras={"positions": [
        {"name": p, "angle_deg": a} for p, a in zip(positions, (0.0, -25.0))],
        "axis": "X", "unit": "deg"})


def build_cockpit():
    lh = 1.3
    # --- liner, floor, firewall face ------------------------------------------------------------
    import geom_rest as R

    G.static("Cabin_Liner", "Cockpit", R.build_liner())
    INSIDE.append("Cabin_Liner")
    hwf = hw_at((0.05, 2.7), FLOOR_Z - 0.01, FLOOR_Z + 0.01, 0.02)
    inside_static("Floor", mk.box((0.0, -1.40, FLOOR_Z), (2 * hwf, 2.70, 0.02), "Mat_Carpet"))
    inside_static("Baggage_Floor", mk.box((0.0, -2.55, 0.99), (2 * hw_at((2.4, 2.8), 0.9, 1.1, 0.03),
                                                              0.50, 0.03), "Mat_Carpet"))
    _seat("Seat_Pilot", PX, SEAT_ARM)
    _seat("Seat_Copilot", -PX, SEAT_ARM)
    _seat("Seat_Rear_L", -0.22, 1.85, 8.0)
    _seat("Seat_Rear_R", 0.22, 1.85, 8.0)

    # --- panel: shell, glare shield -------------------------------------------------------------
    pw = hw_at(0.44, 1.02, 1.52, 0.035)
    inside_static("Instrument_Panel", mk.box((0.0, BY + 0.01, 1.27), (2 * pw, 0.02, 0.50),
                                             "Mat_Panel"))
    EQUIP.append("Instrument_Panel")
    gw = hw_at((0.20, 0.46), 1.52, 1.56, 0.03)
    inside_static("Glare_Shield", mk.box((0.0, -0.33, 1.545), (2 * gw, 0.28, 0.025), "Mat_Panel"))
    EQUIP.append("Glare_Shield")
    inside_static("Panel_Lower", mk.box((0.0, BY + 0.12, 1.00), (2 * pw, 0.24, 0.05), "Mat_Panel"))
    # six-pack
    r = 0.040
    xs = (-0.43, -0.32, -0.21)
    zr1, zr2 = 1.39, 1.28
    _gauge("Instr_ASI", "asi", xs[0], zr1, r)
    _static_dial("Instr_Attitude", "ai", xs[1], zr1, r)
    _gauge("Instr_Altimeter", "alt", xs[2], zr1, r)
    _gauge("Instr_Turn", "turn", xs[0], zr2, r)
    _gauge("Instr_Heading", "compass", xs[1], zr2, r, card=True)
    _gauge("Instr_VSI", "vsi", xs[2], zr2, r)
    # engine cluster
    _gauge("Instr_RPM", "rpm", -0.095, 1.37, 0.048)
    _gauge("Instr_OilTemp", "oilt", -0.105, 1.24, 0.030)
    _gauge("Instr_OilPress", "oilp", -0.040, 1.24, 0.030)
    _gauge("Instr_Fuel_L", "fuel", 0.035, 1.37, 0.030, uv_key="fuel")
    _gauge("Instr_Fuel_R", "fuel", 0.100, 1.37, 0.030, uv_key="fuel")
    _gauge("Instr_EGT", "egt", 0.035, 1.24, 0.030)
    _static_dial("Instr_Suction", "suction", 0.100, 1.24, 0.030)
    # avionics stack (centre-right): GPS/COM x2, audio panel, transponder, autopilot-less
    av = []
    for k, (h, mat) in enumerate(((0.085, "Mat_Radio"), (0.085, "Mat_Radio"), (0.060, "Mat_Radio"),
                                  (0.060, "Mat_Radio"), (0.050, "Mat_Radio"))):
        z = 1.47 - 0.012 - sum(x[0] for x in ((0.085,), (0.085,), (0.06,), (0.06,), (0.05,))[:k]) - h / 2 - 0.002 * k
        av.append(mk.box((0.26, BY - 0.004, z), (0.18, 0.012, h - 0.004), mat))
        av.append(mk.box((0.26, BY - 0.011, z), (0.150, 0.004, h * 0.5), "Mat_Dials_Screen"))
    inside_static("Avionics_Stack", merge(av))
    EQUIP.append("Avionics_Stack")
    # standby switches and breakers lower left
    sw = ["Sw_Master", "Sw_Alt", "Sw_Avionics", "Sw_Fuel_Pump", "Sw_Beacon", "Sw_Landing",
          "Sw_Taxi", "Sw_Nav", "Sw_Strobe", "Sw_Pitot_Heat"]
    for k, nm in enumerate(sw):
        _rocker(nm, -0.47 + 0.047 * k, 1.12)
    cb = []
    for row in range(3):
        for col in range(14):
            cb.append(mk.tube((-0.47 + 0.026 * col, BY - 0.002, 1.065 - 0.026 * row),
                              (-0.47 + 0.026 * col, BY - 0.012, 1.065 - 0.026 * row), 0.007, 6,
                              "Mat_White" if (row + col) % 3 else "Mat_Black"))
    inside_static("Circuit_Breakers", merge(cb))
    # magneto key switch, primer, avionics master label plate
    ko = (-0.47, BY - 0.004, 1.30 + 0.0)
    key = merge([mk.disc((ko[0], BY - 0.0012, 1.20), (0, -1, 0), 0.026, 20, "Mat_Dials",
                         G.MUST["uv_dials"]["plate_magneto"]),
                 mk.obox((ko[0], BY - 0.010, 1.20 - 0.006), (ko[0], BY - 0.010, 1.20 + 0.026), 0.008,
                         0.008, "Mat_Steel", up=(0, 1, 0)),
                 mk.box((ko[0], BY - 0.010, 1.20 + 0.026), (0.016, 0.004, 0.022), "Mat_Black")])
    G.pivot("Sw_Magneto", "Cockpit", (ko[0], BY - 0.004, 1.20), key, lod=False, extras={
        "positions": [{"name": "OFF", "angle_deg": 0.0}, {"name": "R", "angle_deg": -45.0},
                      {"name": "L", "angle_deg": -90.0}, {"name": "BOTH", "angle_deg": -135.0},
                      {"name": "START", "angle_deg": -180.0}], "axis": "Z", "unit": "deg"})
    # lamps
    for nm, x, mat, mean in (("Lamp_Low_Voltage", -0.47, "Mat_Lamp_Red", "bus voltage low"),
                             ("Lamp_Oil_Pressure", -0.42, "Mat_Lamp_Red", "oil pressure low")):
        G.static(nm, "Cockpit", mk.sphere((x, BY - 0.012, 1.46), 0.0085, 8, 6, mat), lod=False)
        LAMPS.append({"node": nm, "colour": "red", "meaning": mean})

    # --- yokes (Skyhawk SP, Y-shaped) and pedals -------------------------------------------------
    def yoke(name, x):
        o = (x, -YOKE_ARM, YOKE_Z)
        col = merge([mk.tube((x, BY + 0.0, YOKE_Z - 0.01), (x, -YOKE_ARM - 0.12, YOKE_Z - 0.01),
                             0.017, 10, "Mat_Steel_Dark"),
                     mk.tube((x, BY + 0.02, YOKE_Z - 0.01), (x, BY - 0.012, YOKE_Z - 0.01), 0.030,
                             12, "Mat_Black")])
        G.pivot(name, "Cockpit", (x, BY, YOKE_Z - 0.01), col, lod=False, extras={"control": {
            "axis": "X", "unit": "deg", "min": -15.0, "max": 15.0, "rest": 0.0, "detents": [],
            "positive": "column_aft"}})
        hubp = (x, -YOKE_ARM - 0.13, YOKE_Z - 0.01)
        ring = []
        for k in range(0, 21):
            a = math.radians(-120 + 240 * k / 20)
            ring.append((x + 0.175 * math.sin(a) * 0.95, hubp[1] - 0.02 * math.cos(a),
                         hubp[2] + 0.07 + 0.145 * math.cos(a) * 0.9 - 0.0))
        grip = merge([mk.polytube(ring, 0.014, 8, "Mat_Black", caps=True),
                      mk.tube(hubp, (x, hubp[1], hubp[2] + 0.07 - 0.145 * 0.5), 0.016, 8, "Mat_Black"),
                      mk.box((x, hubp[1] - 0.012, hubp[2] + 0.07 - 0.00), (0.07, 0.02, 0.05),
                             "Mat_Black")])
        wh = (1.0, 0.0, 0.0)
        G.pivot(name + "_Wheel", name, hubp, grip, hinge_axes=(wh, (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)),
                lod=False, extras={"control": {"axis": "Y", "unit": "deg", "min": -90.0,
                                               "max": 90.0, "rest": 0.0, "detents": [],
                                               "positive": "wheel_top_left"}})
    yoke("Ctl_Yoke", PX)
    yoke("Ctl_Yoke_Copilot", -PX)
    G.point("Pt_Hand_R", (PX + 0.15, -YOKE_ARM - 0.15, YOKE_Z + 0.05), parent="Cockpit")
    # pedals: hanging pedals with toe brakes on both sides
    pd = []
    for sx in (-1.0, 1.0):
        for px_ in (PX, -PX):
            x = px_ + sx * 0.11
            pd.append(mk.box((x, -0.62, 0.72), (0.085, 0.02, 0.15), "Mat_Steel_Dark"))
            pd.append(mk.tube((x, -0.62, 0.80), (x, -0.45, 0.88), 0.010, 6, "Mat_Steel"))
            pd.append(mk.box((x, -0.605, 0.78), (0.07, 0.015, 0.05), "Mat_Black"))  # brake pad
    G.pivot("Ctl_Rudder_Pedals", "Cockpit", (PX, -0.62, 0.72), merge(pd), lod=False, extras={
        "control": {"axis": "Y", "unit": "deg", "min": -15.0, "max": 15.0, "rest": 0.0,
                    "detents": [], "positive": "right_foot_forward"}})
    for nm, sx in (("Ctl_Brake_L", -1.0), ("Ctl_Brake_R", 1.0)):
        o = (PX + sx * 0.11, -0.605, 0.78)
        G.pivot(nm, "Cockpit", (o[0], -0.61, 0.70),
                mk.box((o[0], -0.62, 0.80), (0.075, 0.02, 0.04), "Mat_Black"), lod=False,
                extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 20.0,
                                    "rest": 0.0, "detents": [], "positive": "toe_forward"}})

    # --- pedestal: throttle, mixture, flaps, trim wheel, fuel selector --------------------------
    ped = mk.box((0.0, -0.72, 0.84), (0.22, 0.70, 0.40), "Mat_Panel")
    inside_static("Pedestal", ped)
    EQUIP.append("Pedestal")
    _push_knob("Ctl_Throttle", -0.03, 1.02, 0.44, "Mat_Black", (0.0, 45.0))
    _push_knob("Ctl_Mixture", 0.03, 1.02, 0.44, "Mat_Lamp_Red", (0.0, 45.0))
    G.point("Pt_Hand_L", (-0.03, -0.31, 1.02), parent="Cockpit")
    # flap lever, right of the pedestal (stops 0/10/20/30 deg), lever pushed up lowers... aft = up
    fo = (0.14, -0.55, 0.95)
    fl = merge([mk.tube(fo, (0.14, -0.55, 1.03), 0.006, 6, "Mat_Steel"),
                mk.obox(fo, (0.14, -0.41, 0.97), 0.012, 0.012, "Mat_Steel", up=(0, 0, 1)),
                mk.box((0.14, -0.40, 0.975), (0.03, 0.04, 0.025), "Mat_Black")])
    G.pivot("Ctl_Flaps", "Cockpit", fo, fl, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": 30.0, "rest": 0.0,
        "positive": "lever_down_lowers", "detents": [0.0, 10.0, 20.0, 30.0]}})
    # elevator trim wheel in the pedestal
    to = (0.0, -0.80, 0.80)
    tw = merge([mk.torus(to, (1, 0, 0), 0.055, 0.012, 24, 6, "Mat_Black"),
                mk.tube(mk.vadd(to, (-0.03, 0, 0)), mk.vadd(to, (0.03, 0, 0)), 0.02, 8, "Mat_Steel")])
    G.pivot("Ctl_Trim_Wheel_Pitch", "Cockpit", to, tw, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -360.0, "max": 360.0, "rest": 0.0, "detents": [],
        "positive": "wheel_forward_nose_down"}})
    # fuel selector valve (BOTH / LEFT / RIGHT / OFF) on the floor in front of the seats
    fs = merge([mk.tube((0.0, -0.82, 0.62), (0.0, -0.82, 0.70), 0.03, 10, "Mat_Steel_Dark"),
                mk.box((0.0, -0.82, 0.715), (0.10, 0.03, 0.018), "Mat_Black")])
    G.pivot("Ctl_Fuel_Selector", "Cockpit", (0.0, -0.82, 0.70), fs, lod=False, extras={"positions": [
        {"name": "OFF", "angle_deg": 0.0}, {"name": "LEFT", "angle_deg": -90.0},
        {"name": "BOTH", "angle_deg": -180.0}, {"name": "RIGHT", "angle_deg": -270.0}],
        "control": {"axis": "Z", "unit": "deg", "min": -270.0, "max": 0.0, "rest": -180.0,
                    "detents": [0.0, -90.0, -180.0, -270.0], "positive": "knob_clockwise"}})
    inside_static("Park_Brake_Handle", mk.tube((-0.45, -0.46, 0.92), (-0.45, -0.40, 0.92), 0.012, 8,
                                               "Mat_Black"))

    # --- fuel tanks (two 28 gal wing tanks, arm 1.219 m: TCDS) -----------------------------------
    lit = 28 * 3.785
    tk = []
    for sx, nm in ((1.0, "R"), (-1.0, "L")):
        x0, x1 = 0.90, 2.70
        arm0, arm1 = 0.85, 1.55
        zc = G.chord_line_z((x0 + x1) / 2, (arm0 + arm1) / 2)
        zt = min(G.wing_surface_z(x, s, True) for x in (x0, x1) for s in (arm0, arm1)) - 0.015
        zb = max(G.wing_surface_z(x, s, False) for x in (x0, x1) for s in (arm0, arm1)) + 0.015
        m = mk.box((sx * (x0 + x1) / 2, -(arm0 + arm1) / 2, (zt + zb) / 2),
                   (x1 - x0, arm1 - arm0, zt - zb), "Mat_Alu")
        G.static(f"Fuel_Tank_{nm}", "Exterior", m)
        tk.append(f"Fuel_Tank_{nm}")
    G.MUST["tank_litres"] = {"left": lit, "right": lit}
    G.MUST["fuel_tank_nodes"] = tk
    G.MUST["equipment_nodes"] = list(EQUIP)
    G.MUST["lamps"] = LAMPS
    G.MUST["occupant_cg"] = (0.0, -SEAT_ARM, SEAT_Z + 0.25)
