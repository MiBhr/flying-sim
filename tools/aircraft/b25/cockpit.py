"""Flight deck of the B-25J (b25): instrument panel, controls, pedestal and the two pilots' seats.

Arrangement after the Pilot Training Manual, pp. 20-22, and the photograph of the Canadian Warplane
Heritage aircraft; the places of single dials are simplified (README "Cockpit"). The dial scales follow the
operating limits of the manual, their faces are redrawn. Same frame as geom.py. Other stations: cabin.py.
"""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import lerp, merge

PANEL_S = 2.50
BY = -PANEL_S
FLOOR = -0.03
PILOT_X = 0.36
SEAT_S, SEAT_Z = 3.20, 0.17
EYE = (-PILOT_X, -3.12, 0.99)


def lin(v0, v1, a=135.0):
    return [(float(v0), -a), (float(v1), a)]


# face: (scale as (value, clock degrees), labelled marks, small step, legend, divisor of the figures)
FACES = {
    "asi": ([(50.0, -160.0), (200.0, 40.0), (400.0, 160.0)], [50, 100, 150, 200, 250, 300, 350, 400], 10, "MPH", 10),
    "alt": ([(0.0, 0.0), (1000.0, 360.0)], range(0, 1000, 100), 20, "FEET", 100),
    "vsi": ([(-4000.0, -260.0), (4000.0, 80.0)], [-4000, -2000, 0, 2000, 4000], 500, "FT/MIN", 1000),
    "turn": ([(-1.0, -40.0), (1.0, 40.0)], [], 1.0, "2 MIN TURN", 1),
    "map": (lin(10, 60, 150), [10, 20, 30, 40, 50, 60], 2, "IN HG", 1),
    "rpm": (lin(0, 3500, 150), range(0, 3501, 500), 100, "RPM", 100),
    "oilt": (lin(0, 120), [0, 40, 80, 120], 10, "OIL C", 1),
    "oilp": (lin(0, 200), [0, 50, 100, 150, 200], 10, "OIL PSI", 1),
    "cht": (lin(0, 350), [0, 100, 200, 300], 25, "CYL C", 1),
    "fuelp": (lin(0, 25), [0, 5, 10, 15, 20, 25], 1, "FUEL PSI", 1),
    "carb": (lin(-50, 50), [-50, -25, 0, 25, 50], 5, "CARB C", 1),
    "fuelm": (lin(0, 340), [0, 100, 200, 300], 20, "FUEL MAIN", 10),
    "fuela": (lin(0, 160), [0, 50, 100, 150], 10, "FUEL AUX", 10),
    "hyd": (lin(0, 2000), [0, 500, 1000, 1500, 2000], 100, "HYD PSI", 100),
    "suction": (lin(0, 10), [0, 2, 4, 6, 8, 10], 1, "SUCTION", 1),
    "flap": ([(0.0, -90.0), (45.0, 0.0)], [0, 15, 30, 45], 5, "FLAPS", 1),
    "clock": ([(0.0, 0.0), (12.0, 360.0)], range(1, 13), 0.2, None, 1),
    "oat": (lin(-50, 50), [-50, 0, 50], 10, "AIR C", 1),
}
INSIDE = []  # mesh nodes that build.py checks against the fuselage skin
EQUIP = []
LAMPS = []


def inside_static(name, mesh, equip=False, **kw):
    G.static(name, "Cockpit", mesh, **kw)
    INSIDE.append(name)
    if equip:
        EQUIP.append(name)
    return name


def panel_top(x):
    return 0.90 - 0.36 * (abs(x) / 0.64) ** 2.2


def _scale(face, n=9):
    pts = FACES[face][0]
    c0 = pts[0][1]
    if len(pts) == 2:
        (v0, a0), (v1, a1) = pts
        pts = [(lerp(v0, v1, k / (n - 1)), lerp(a0, a1, k / (n - 1))) for k in range(n)]
    return [{"value": round(v, 6), "angle_deg": round(-(a - c0), 6)} for v, a in pts]


def _instrument(quantity, unit, scale, wraps=False, **more):
    return {"instrument": {"quantity": quantity, "unit": unit, "axis": "Z", "wraps": wraps, "scale": scale, **more}}


def _bezel(name, face, cx, cz, r):
    yf = BY - 0.006
    uv = G.MUST["uv_dials"][face]
    G.node(name, "Cockpit", "mesh", origin=(cx, yf, cz), keep_normals=True, lod=False, mesh=merge([
        mk.lathe([(r * 1.17, 0.006), (r * 1.17, -0.001), (r * 1.10, -0.004), (r * 1.0, -0.004), (r * 0.99, 0.0015)], (cx, yf, cz), (0, 1, 0), 28, "Mat_Black"),
        mk.disc((cx, yf - 0.0002, cz), (0, -1, 0), r, 28, "Mat_Dials", uv),
        mk.disc((cx, yf - 0.0055, cz), (0, -1, 0), r, 20, "Mat_Glass")]))
    for f in range(4):
        a = math.pi / 4 + math.pi / 2 * f
        SCREWS.append(mk.disc((cx + 1.28 * r * math.cos(a), BY - 0.0007, cz + 1.28 * r * math.sin(a)), (0, -1, 0), 0.0032, 6, "Mat_Steel"))
    return (cx, yf - 0.0022, cz)


SCREWS = []


def _needle(o, r, c0, mat="Mat_Needle_White", length=0.84, width=0.05, lift=0.0, mark=None):
    """Needle pointing to the clock angle c0 (the first mark of the scale)."""
    o = (o[0], o[1] - lift, o[2])
    a = math.radians(c0)
    d, side = (math.sin(a), 0.0, math.cos(a)), (math.cos(a), 0.0, -math.sin(a))
    w = r * width
    at = lambda t, k: mk.vadd(o, mk.vadd(mk.vmul(d, r * t), mk.vmul(side, w * k)))
    m = mk.Mesh(mat)
    m.v = [at(-0.22, 1), at(-0.22, -1), at(length * 0.8, -0.8), at(length, 0.0), at(length * 0.8, 0.8)]
    m.face((0, 1, 2, 3, 4))
    parts = [m, mk.disc((o[0], o[1] - 0.0004, o[2]), (0, -1, 0), r * 0.10, 10, "Mat_Black")]
    del mark
    return o, merge(parts)


def _pointer(node, body, o, mesh, extras):
    G.node(node, body, origin=o, extras=extras)
    G.node(node + "_Mesh", node, "mesh", origin=o, mesh=mesh, keep_normals=True, lod=False)


def gauge(name, face, cx, cz, r, needles):
    """needles: [(suffix, quantity, unit)]; two of them stand for the left (white) and right (yellow) engine."""
    o = _bezel(name, face, cx, cz, r)
    c0 = FACES[face][0][0][1]
    for i, (suffix, quantity, unit) in enumerate(needles):
        oo, m = _needle(o, r, c0, "Mat_Needle_White" if i == 0 else "Mat_Prop_Tip", 0.84 - 0.06 * i, lift=0.0006 * i)
        _pointer(f"{name}{suffix}", name, oo, m, _instrument(quantity, unit, _scale(face)))


def altimeter(name, cx, cz, r):
    o = _bezel(name, "alt", cx, cz, r)
    turn = lambda top: [{"value": 0.0, "angle_deg": 0.0}, {"value": top / 2, "angle_deg": -180.0}, {"value": top, "angle_deg": -360.0}]
    oo, m = _needle(o, r, 0.0, length=0.55, width=0.08)
    _pointer(name + "_Thousands", name, oo, m, _instrument("altitude_ft", "ft", turn(10000.0), True))
    oo, m = _needle(o, r, 0.0, length=0.88, lift=0.0007)
    _pointer(name + "_Hundreds", name, oo, m, _instrument("altitude_ft", "ft", turn(1000.0), True))


def gyro(name, cx, cz, r):
    """Directional gyro: the card turns behind a fixed mark."""
    o = _bezel(name, "blank", cx, cz, r)
    card = mk.disc(o, (0, -1, 0), r * 0.94, 32, "Mat_Dials", G.MUST["uv_dials"]["compass"])
    _pointer(name + "_Card", name, o, card, _instrument("heading_deg", "deg", [{"value": 0.0, "angle_deg": 0.0}, {"value": 180.0, "angle_deg": 180.0},
                                                                              {"value": 360.0, "angle_deg": 360.0}], True))
    G.static(name + "_Mark", "Cockpit", mk.box((cx, o[1] - 0.002, cz + r * 0.82), (0.0025, 0.0006, r * 0.3), "Mat_Prop_Tip"), lod=False)


def horizon(name, cx, cz, r):
    """Flight indicator: the card rolls, the bar moves up and down with the pitch attitude."""
    o = _bezel(name, "blank", cx, cz, r)
    turn = [{"value": -180.0, "angle_deg": -180.0}, {"value": 0.0, "angle_deg": 0.0}, {"value": 180.0, "angle_deg": 180.0}]
    card = mk.disc(o, (0, -1, 0), r * 0.96, 32, "Mat_Dials", G.MUST["uv_dials"]["horizon"])
    _pointer(name + "_Bank", name, o, card, _instrument("roll_deg", "deg", turn))
    b = (cx, o[1] - 0.0007, cz)
    G.node(name + "_Bar", name + "_Bank", origin=b, extras={"instrument": {
        "quantity": "pitch_deg", "unit": "deg", "axis": "Y", "travel": True, "wraps": False,
        "scale": [{"value": -45.0, "offset_m": round(r * 0.6, 6)}, {"value": 0.0, "offset_m": 0.0}, {"value": 45.0, "offset_m": round(-r * 0.6, 6)}]}})
    G.node(name + "_Bar_Mesh", name + "_Bar", "mesh", origin=b, keep_normals=True, lod=False, mesh=mk.box(b, (r * 1.45, 0.0005, 0.0022), "Mat_Needle_White"))
    G.static(name + "_Aeroplane", "Cockpit", merge([mk.box((cx + sx * r * 0.33, o[1] - 0.002, cz), (r * 0.34, 0.0005, 0.002), "Mat_Prop_Tip") for sx in (-1, 1)]), lod=False)


def _panel():
    xs = [lerp(-0.655, 0.655, k / 40) for k in range(41)]
    top = [(x, min(panel_top(x), 0.90)) for x in xs]
    outline = [(-0.655, 0.44), (0.655, 0.44)] + top[::-1]
    face = mk.plate(outline, 0.008, "Mat_Black", origin=(0.0, BY + 0.004, 0.0), u=(1, 0, 0), v=(0, 0, 1))
    lower = mk.box((0.0, BY + 0.004, 0.345), (1.10, 0.008, 0.19), "Mat_Black")
    inside_static("Instrument_Panel", merge([face, lower]), True)
    pts = [(x, BY - 0.045, z + 0.012) for x, z in top]
    shield = G.ribbon(pts, [(0.0, 0.0, 1.0)] * len(pts), 0.13, 0.012, "Mat_Leather")
    inside_static("Glare_Shield", shield)

    r = 0.0335
    ys = {"asi": "airspeed_mph"}
    for side, sx in (("", -1.0), ("_Copilot", 1.0)):
        x = lambda d: sx * PILOT_X + d
        gauge("Instr_ASI" + side, "asi", x(-0.082), 0.685, r, [("_Needle", ys["asi"], "mph")])
        horizon("Instr_Horizon" + side, x(0.0), 0.690, r)
        altimeter("Instr_Altimeter" + side, x(0.082), 0.685, r)
        gauge("Instr_Turn" + side, "turn", x(-0.082), 0.595, r, [("_Needle", "turn_rate_std", "1")])
        gyro("Instr_DG" + side, x(0.0), 0.600, r)
        gauge("Instr_VSI" + side, "vsi", x(0.082), 0.595, r, [("_Needle", "vertical_speed_fpm", "ft/min")])
    pair = lambda q, u: [("_1", q + "_1", u), ("_2", q + "_2", u)]
    x0, dx = -0.130, 0.0865
    g = 0.033
    gauge("Instr_Clock", "clock", x0, 0.825, g, [("_Hour", "clock_hours", "h"), ("_Minute", "clock_minutes", "min")])
    gauge("Instr_Manifold", "map", x0 + dx, 0.835, g, pair("manifold_pressure_inhg", "inHg"))
    gauge("Instr_Tachometer", "rpm", x0 + 2 * dx, 0.835, g, pair("engine_rpm", "1/min"))
    gauge("Instr_Suction", "suction", x0 + 3 * dx, 0.825, g, [("_Needle", "suction_inhg", "inHg")])
    gauge("Instr_Oil_Pressure", "oilp", x0, 0.74, g, pair("oil_pressure_psi", "psi"))
    gauge("Instr_Oil_Temp", "oilt", x0 + dx, 0.748, g, pair("oil_temperature_c", "C"))
    gauge("Instr_Cylinder_Temp", "cht", x0 + 2 * dx, 0.748, g, pair("cylinder_temperature_c", "C"))
    gauge("Instr_Fuel_Pressure", "fuelp", x0 + 3 * dx, 0.74, g, pair("fuel_pressure_psi", "psi"))
    gauge("Instr_Carb_Temp", "carb", x0, 0.654, g, pair("carburettor_temperature_c", "C"))
    gauge("Instr_Flaps", "flap", x0 + dx, 0.661, g, [("_Needle", "flaps_deg", "deg")])
    gauge("Instr_Hydraulic", "hyd", x0 + 2 * dx, 0.661, g, [("_Needle", "hydraulic_pressure_psi", "psi")])
    gauge("Instr_Air_Temp", "oat", x0 + 3 * dx, 0.654, g, [("_Needle", "air_temperature_c", "C")])
    gauge("Instr_Fuel_Main", "fuelm", x0 + dx, 0.574, g, pair("fuel_main_gal", "gal"))
    gauge("Instr_Fuel_Aux", "fuela", x0 + 2 * dx, 0.574, g, pair("fuel_aux_gal", "gal"))
    # two hands of the clock differ in length and speed: the minute hand turns once an hour
    n = G.NODES["Instr_Clock_Minute"]
    n["extras"] = _instrument("clock_minutes", "min", [{"value": 0.0, "angle_deg": 0.0}, {"value": 30.0, "angle_deg": -180.0}, {"value": 60.0, "angle_deg": -360.0}], True)
    G.NODES["Instr_Clock_Hour"]["extras"]["instrument"]["wraps"] = True

    for side, x in (("L", x0 - 0.012), ("N", x0 + 0.012), ("R", x0 + 0.036)):
        nm = f"Lamp_Gear_{side}"
        G.static(nm, "Cockpit", mk.sphere((x, BY - 0.004, 0.594), 0.007, 10, 6, "Mat_Lamp_Green"), lod=False)
        LAMPS.append({"node": nm, "colour": "green", "meaning": f"gear {side} down and locked"})
    G.static("Panel_Screws", "Cockpit", merge(SCREWS), keep_normals=True, lod=False)

    def placard(key, cx, cz, w, h):
        rp = G.MUST["uv_dials"][key]
        y = BY - 0.0012
        G.static(f"Placard_{key.capitalize()}", "Cockpit", mk.quad((cx - w / 2, y, cz - h / 2), (cx + w / 2, y, cz - h / 2), (cx + w / 2, y, cz + h / 2), (cx - w / 2, y, cz + h / 2),
                 "Mat_Dials", ((rp[0], rp[1]), (rp[2], rp[1]), (rp[2], rp[3]), (rp[0], rp[3]))), keep_normals=True, lod=False)
    placard("limits", 0.204, 0.60, 0.068, 0.0476)
    placard("serial", 0.215, 0.80, 0.09, 0.022)

    # lower switch panel: ignition, landing lights, pumps, primers, starters, pitot heat [manual p. 21]
    sw = ["Battery_L", "Battery_R", "Ignition_1", "Ignition_2", "Booster_1", "Booster_2", "Oil_Dilution", "Primer", "Starter_1", "Starter_2",
          "Landing_Light_L", "Landing_Light_R", "Nav_Lights", "Pitot_Heat"]
    for i, nm in enumerate(sw):
        cx, cz = -0.49 + 0.043 * (i % 7), 0.40 - 0.055 * (i // 7)
        o = (cx, BY - 0.001, cz)
        lever = merge([mk.tube(o, (cx, o[1] - 0.020, cz - 0.009), 0.0024, 6, "Mat_Steel", 0.0036)])
        G.static(f"Sw_{nm}_Plate", "Cockpit", merge([mk.tube((cx, BY, cz), (cx, BY - 0.004, cz), 0.0065, 8, "Mat_Steel_Dark")]), lod=False)
        G.pivot(f"Sw_{nm}", "Cockpit", o, lever, lod=False, extras={"positions": [{"name": "OFF", "angle_deg": 0.0}, {"name": "ON", "angle_deg": 48.0}], "axis": "X", "unit": "deg"})
    for i in (1, 2):  # feathering buttons
        o = (-0.03 + 0.06 * (i - 1), BY - 0.001, 0.485)
        G.static(f"Feathering_Guard_{i}", "Cockpit", mk.torus((o[0], BY - 0.004, o[2]), (0, 1, 0), 0.015, 0.003, 16, 6, "Mat_Steel"), lod=False)
        G.pivot(f"Ctl_Feather_{i}", "Cockpit", o, mk.tube(o, (o[0], o[1] - 0.014, o[2]), 0.011, 14, "Mat_Lamp_Red"), lod=False,
                extras=G.control("Z", -0.008, 0.0, "feathering", "released", "m"))
    # magnetic compass on the centre post
    c = (0.0, -2.60, 1.075)
    inside_static("Compass_Magnetic", merge([mk.sphere(c, 0.035, 16, 10, "Mat_Black"), mk.box((0, c[1] - 0.031, c[2]), (0.036, 0.012, 0.018), "Mat_Steel_Dark"),
                                             mk.tube(c, (0, -2.585, 1.16), 0.007, 8, "Mat_Black")]))


def _yokes():
    """Columns in green tubes with the half wheel and its two horns [photo CWH]."""
    for side, sx in (("", -1.0), ("_Copilot", 1.0)):
        p = (sx * PILOT_X, -2.68, FLOOR + 0.04)
        top = (p[0], p[1] - 0.05, 0.525)
        col = merge([mk.tube(p, mk.vadd(top, (0, 0, -0.05)), 0.040, 16, "Mat_Interior", 0.046), mk.sphere(top, 0.052, 14, 10, "Mat_Interior"),
                     mk.tube(mk.vadd(p, (0, 0, -0.03)), mk.vadd(p, (0, 0, 0.03)), 0.060, 16, "Mat_Interior")])
        col.smooth_angle = 40.0
        G.pivot("Ctl_Yoke" + side, "Cockpit", p, col, lod=False, extras=G.control("X", -13.0, 13.0, "yoke", "column_aft"))
        t = math.radians(18.0)
        w = (0.0, -math.cos(t), math.sin(t))
        x = (1.0, 0.0, 0.0)
        u = mk.vcross(x, w)
        u = u if u[2] > 0 else mk.vmul(u, -1.0)
        hub = mk.vadd(top, mk.vmul(w, 0.085))
        at = lambda a, b: mk.vadd(hub, mk.vadd(mk.vmul(x, a), mk.vmul(u, b)))
        parts = [mk.tube(top, hub, 0.024, 12, "Mat_Steel_Dark"), mk.sphere(hub, 0.024, 12, 8, "Mat_Chrome")]
        parts.append(mk.tube(mk.vadd(hub, mk.vmul(w, -0.012)), mk.vadd(hub, mk.vmul(w, 0.004)), 0.045, 20, "Mat_Steel_Dark"))
        for k in (-1.0, 1.0):
            rim = [at(k * 0.105, 0.110), at(k * 0.140, 0.085), at(k * 0.162, 0.035), at(k * 0.166, -0.025), at(k * 0.150, -0.072), at(k * 0.118, -0.088), at(k * 0.07, -0.062), at(k * 0.02, -0.022)]
            parts.append(mk.polytube([tuple(q) for q in _smooth(rim)], 0.0125, 10, "Mat_Black"))
            parts.append(mk.tube(at(k * 0.02, 0.012), at(k * 0.110, 0.092), 0.011, 10, "Mat_Black"))
            parts.append(mk.tube(at(k * 0.088, 0.100), at(k * 0.122, 0.132), 0.017, 12, "Mat_Alu", 0.013))
        m = merge(parts)
        m.smooth_angle = 45.0
        G.pivot("Ctl_Yoke_Wheel" + side, "Ctl_Yoke" + side, top, m, hinge_axes=(x, mk.vmul(w, 1.0), mk.vcross(x, w)), lod=False,
                extras=G.control("Y", -90.0, 90.0, "yoke_wheel", "wheel_top_left"))
        if sx < 0:
            G.point("Pt_Hand_L", at(-0.16, 0.0), parent="Cockpit")
        q = (p[0], -2.40 - 0.16, 0.10)  # pedals: brake pads that turn with the bar
        ped = []
        for k in (-1.0, 1.0):
            c = (q[0] + k * 0.105, q[1], q[2])
            ped += [mk.obox(mk.vadd(c, (0, 0.02, -0.11)), mk.vadd(c, (0, 0.05, 0.10)), 0.115, 0.012, "Mat_Interior", up=(0, 1, 0)),
                    mk.tube(mk.vadd(c, (0, 0.03, 0.0)), (q[0], q[1] + 0.03, q[2] - 0.05), 0.010, 6, "Mat_Steel")]
            ped += [mk.box(mk.vadd(c, (0, 0.014 + 0.0045 * i, -0.07 + 0.035 * i)), (0.095, 0.006, 0.008), "Mat_Steel") for i in range(5)]
        G.pivot("Ctl_Rudder_Pedals" + side, "Cockpit", q, merge(ped), lod=False, extras=G.control("Y", -15.0, 15.0, "pedals", "right_foot_forward"))


def _smooth(pts, sub=5):
    out = []
    n = len(pts)
    for i in range(n - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (-p + 3 * q - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [pts[-1]]


def _pedestal():
    """Engine levers above, supercharger and carburettor heat below them, gear, flap and cowl-flap levers on the floor box."""
    prof = [(-2.505, FLOOR), (-2.505, 0.475), (-2.56, 0.485), (-2.62, 0.47), (-2.68, 0.43), (-2.73, 0.36), (-2.75, 0.28), (-2.74, 0.20), (-2.77, 0.15), (-2.80, 0.08), (-2.80, FLOOR)]
    body = mk.plate(prof, 0.17, "Mat_Interior", origin=(0, 0, 0), u=(0, 1, 0), v=(0, 0, 1))
    slots = [mk.obox((x, -2.60, 0.4895), (x, -2.70, 0.422), 0.006, 0.004, "Mat_Black", up=(0, -0.55, 0.83)) for x in (-0.060, -0.040, -0.010, 0.010, 0.040, 0.060)]
    floor_box = mk.box((0.0, -3.02, 0.045), (0.21, 0.26, 0.15), "Mat_Black")
    knob = mk.tube((-0.085, -2.66, 0.27), (-0.115, -2.66, 0.27), 0.030, 14, "Mat_Alu")
    ped = merge([body, *slots, knob])
    ped.smooth_angle = 25.0
    inside_static("Pedestal", ped, True)
    inside_static("Pedestal_Floor", floor_box)

    def lever(name, x, y, z, ln, lean, knob_mat, lo, hi, kind, positive, shape="ball", **more):
        o = (x, y, z)
        a = math.radians(lean)
        tip = (x, y + ln * math.sin(a), z + ln * math.cos(a))
        k = mk.sphere(tip, 0.0125, 12, 8, knob_mat, (0.9, 1.2, 1.2)) if shape == "ball" else mk.tube(mk.vadd(tip, (-0.014, 0, 0)), mk.vadd(tip, (0.014, 0, 0)), 0.013, 12, knob_mat)
        G.pivot(name, "Cockpit", o, merge([mk.obox(o, tip, 0.004, 0.009, "Mat_Steel", up=(0, 1, 0)), k]), lod=False, extras=G.control("X", lo, hi, kind, positive, **more))
        return tip
    y, z = -2.615, 0.375  # the levers' common shaft inside the pedestal
    for i, d in ((1, -0.010), (2, 0.010)):
        tip = lever(f"Ctl_Throttle_{i}", -0.050 + d, y, z, 0.225, -38.0, "Mat_Black", -48.0, 0.0, "throttle", "lever_aft_closes", "bar")
        lever(f"Ctl_Prop_{i}", d, y, z, 0.215, -30.0, "Mat_Black", -45.0, 0.0, "propeller", "lever_aft_low_rpm")
        lever(f"Ctl_Mixture_{i}", 0.050 + d, y, z, 0.205, -38.0, "Mat_Lamp_Red", -45.0, 0.0, "mixture", "lever_aft_lean")
        lever(f"Ctl_Supercharger_{i}", -0.045 + d, -2.715, 0.155, 0.095, -55.0, "Mat_Black", 0.0, 35.0, "supercharger", "low_to_high")
        lever(f"Ctl_Carb_Heat_{i}", 0.045 + d, -2.715, 0.155, 0.090, -55.0, "Mat_Alu", 0.0, 35.0, "carburettor_heat", "cold_to_hot")
    G.point("Pt_Hand_R", tip, parent="Cockpit")
    lever("Ctl_Flaps", -0.060, -3.02, 0.115, 0.085, 22.0, "Mat_Black", 0.0, 45.0, "flaps", "lever_aft_lowers", "bar", detents=[0.0, 10.0, 20.0, 45.0])
    lever("Ctl_Gear", 0.0, -3.02, 0.115, 0.100, 22.0, "Mat_Lamp_Red", 0.0, 45.0, "landing_gear", "lever_aft_retracts")
    for i, x in ((1, 0.050), (2, 0.075)):
        lever(f"Ctl_Cowl_Flaps_{i}", x, -3.02, 0.115, 0.080, 22.0, "Mat_Alu", 0.0, 40.0, "cowl_flaps", "open")
    to = (-0.112, -2.70, 0.10)
    wheel = merge([mk.torus(to, (1, 0, 0), 0.082, 0.010, 28, 8, "Mat_Black"), mk.tube(mk.vadd(to, (-0.012, 0, 0)), mk.vadd(to, (0.025, 0, 0)), 0.018, 12, "Mat_Steel")]
                  + [mk.obox(to, mk.vadd(to, (0, 0.082 * math.cos(a), 0.082 * math.sin(a))), 0.008, 0.014, "Mat_Steel_Dark", up=(1, 0, 0)) for a in (0.5, 2.6, 4.7)])
    G.pivot("Ctl_Trim_Elevator", "Cockpit", to, wheel, lod=False, extras=G.control("X", -720.0, 720.0, "trim_elevator", "nose_down"))
    for name, x, kind, positive in (("Ctl_Trim_Aileron", -0.045, "trim_aileron", "left_wing_down"), ("Ctl_Trim_Rudder", 0.045, "trim_rudder", "nose_left")):
        o = (x, -3.20, FLOOR + 0.075)
        k = merge([mk.tube(o, mk.vadd(o, (0, 0, 0.022)), 0.033, 18, "Mat_Black", 0.030), mk.box(mk.vadd(o, (0, 0.016, 0.0235)), (0.004, 0.028, 0.003), "Mat_Needle_White")])
        G.pivot(name, "Cockpit", o, k, lod=False, hinge_axes=((0, 0, 1), (1, 0, 0), (0, 1, 0)), extras=G.control("X", -360.0, 360.0, kind, positive))
    inside_static("Pedestal_Trim", mk.box((0.0, -3.20, FLOOR + 0.040), (0.19, 0.09, 0.07), "Mat_Interior"))
    o = (0.115, BY - 0.002, 0.315)
    G.pivot("Ctl_Parking_Brake", "Cockpit", o, merge([mk.tube(o, mk.vadd(o, (0, -0.03, 0)), 0.005, 8, "Mat_Steel"), mk.box(mk.vadd(o, (0, -0.034, 0)), (0.05, 0.010, 0.016), "Mat_Lamp_Red")]),
            lod=False, extras=G.control("Z", 0.0, 0.04, "parking_brake", "pulled_out", "m"))


def _seats():
    """Bucket seats in grey-blue with armoured backs and brown cushions [photo CWH]."""
    for side, sx in (("Pilot", -1.0), ("Copilot", 1.0)):
        x, s, z = sx * PILOT_X, SEAT_S, SEAT_Z
        parts = [mk.box((x, -s, z - 0.03), (0.46, 0.44, 0.05), "Mat_Seat"), _cushion((x, -s + 0.005, z + 0.030), 0.41, 0.40, 0.075)]
        back = [(-0.23, 0.0), (0.23, 0.0), (0.23, 0.50), (0.205, 0.585), (0.13, 0.63), (-0.13, 0.63), (-0.205, 0.585), (-0.23, 0.50)]
        lean = (0.0, -0.17, 0.985)
        bo = (x, -s - 0.215, z)
        parts.append(mk.plate(back, 0.016, "Mat_Seat", origin=bo, u=(1, 0, 0), v=lean))
        parts.append(mk.plate([(a * 0.86, 0.03 + b * 0.88) for a, b in back], 0.05, "Mat_Cushion", origin=mk.vadd(bo, (0, 0.030, 0)), u=(1, 0, 0), v=lean))
        parts.append(mk.plate([(-0.12, 0.65), (0.12, 0.65), (0.12, 0.83), (0.07, 0.88), (-0.07, 0.88), (-0.12, 0.83)], 0.012, "Mat_Seat", origin=bo, u=(1, 0, 0), v=lean))
        for k in (-1.0, 1.0):
            parts.append(mk.box((x + k * 0.225, -s - 0.03, z + 0.09), (0.012, 0.36, 0.20), "Mat_Seat"))
            parts.append(mk.tube((x + k * 0.17, -s - 0.24, FLOOR), (x + k * 0.17, -s - 0.245, z + 0.40), 0.019, 10, "Mat_Alu"))
            parts.append(mk.tube((x + k * 0.17, -s + 0.19, FLOOR), (x + k * 0.17, -s + 0.19, z - 0.05), 0.015, 8, "Mat_Steel_Dark"))
            parts.append(mk.obox((x + k * 0.075, -s - 0.165, z + 0.52), (x + k * 0.075, -s - 0.150, z + 0.10), 0.045, 0.004, "Mat_Webbing", up=(0, 1, 0)))
        parts.append(mk.obox((x - 0.20, -s - 0.02, z + 0.083), (x + 0.20, -s - 0.02, z + 0.083), 0.045, 0.004, "Mat_Webbing"))
        m = merge(parts)
        m.smooth_angle = 35.0
        inside_static(f"Seat_{side}", m, True)


def _cushion(c, w, d, h):
    m = mk.lens_plate([(a * w / 2, b * d / 2) for a, b in ((-1, -0.9), (-0.9, -1), (0.9, -1), (1, -0.9), (1, 0.9), (0.9, 1), (-0.9, 1), (-1, 0.9))], h, "Mat_Cushion", origin=c, inset=0.03, steps=3)
    return m


def _overhead():
    """Radio control boxes and spotlights under the roof, side consoles, sun blind rails [photo; places assumed]."""
    parts = [mk.box((0.0, -3.98, 1.205), (0.42, 0.20, 0.09), "Mat_Radio")]
    for i in range(3):
        parts.append(mk.box((-0.13 + 0.13 * i, -3.879, 1.205), (0.115, 0.006, 0.075), "Mat_Black"))
        parts += [mk.tube((-0.13 + 0.13 * i + dx, -3.877, 1.20), (-0.13 + 0.13 * i + dx, -3.862, 1.20), 0.010, 10, "Mat_Black") for dx in (-0.03, 0.03)]
    inside_static("Radio_Controls_Overhead", merge(parts), True)
    side = []
    for sx in (-1.0, 1.0):
        side += [mk.box((sx * 0.655, -3.12, 0.56), (0.055, 0.95, 0.04), "Mat_Interior"), mk.box((sx * 0.665, -2.92, 0.46), (0.04, 0.22, 0.15), "Mat_Black"),
                 mk.box((sx * 0.665, -3.24, 0.45), (0.04, 0.16, 0.12), "Mat_Radio")]
        side += [mk.tube((sx * 0.643, -2.86 - 0.045 * i, 0.47), (sx * 0.630, -2.86 - 0.045 * i, 0.47), 0.011, 10, "Mat_Alu") for i in range(4)]
        side.append(mk.polytube([(sx * 0.66, -2.62, 0.40), (sx * 0.665, -2.9, 0.33), (sx * 0.665, -3.5, 0.32), (sx * 0.66, -3.78, 0.20)], 0.011, 6, "Mat_Steel"))
    inside_static("Side_Consoles", merge(side), True)


def build_cockpit():
    del SCREWS[:]
    G.MUST["eye_pilot"] = EYE
    fl = mk.box((0.0, -(2.30 + 3.78) / 2, FLOOR - 0.007), (1.36, 1.48, 0.012), "Mat_Floor")
    inside_static("Floor_Cockpit", fl)
    _panel()
    _yokes()
    _pedestal()
    _seats()
    _overhead()
