"""Crew stations of the PZL.37B: commander / bomb aimer / nose gunner in the glazed nose, the pilot
under the "limousine" canopy (seated left of the centre line), the upper rear gunner under the
hood, the radio operator / lower gunner above the ventral gondola; fuselage bomb bay and fuel tanks.

Sources: Modelarz 9/1958 sheet (sketch 1: pilot's cabin, sketch 2: instrument panel, sketch 3:
cabin perspective, after the "Instrukcja użytkowania samolotu Łoś"), pl.wikipedia, polot.net,
1939.pl. The printed dial faces are too small to read: the scales below are period-typical and
marked "verify" in the README coverage table. Same frame as geom.py.
"""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import merge

# dial scales: (value, clock angle in degrees clockwise from 12 o'clock)
SCALES = {
    "asi": ([(50.0, -150.0), (500.0, 150.0)], "airspeed_kmh", "km/h"),
    "alt": ([(0.0, 0.0), (10000.0, 324.0)], "altitude_m", "m"),
    "vsi": ([(-10.0, -150.0), (10.0, 150.0)], "vertical_speed_ms", "m/s"),
    "turn": ([(-1.0, -40.0), (1.0, 40.0)], "turn_rate_std", "1"),
    "rpm": ([(0.0, -135.0), (3000.0, 135.0)], "engine_rpm", "1/min"),
    "boost": ([(300.0, -135.0), (1100.0, 135.0)], "manifold_pressure_mmhg", "mmHg"),
    "oilt": ([(0.0, -120.0), (120.0, 120.0)], "oil_temperature_c", "C"),
    "fuel": ([(0.0, -120.0), (1246.0, 120.0)], "fuel_contents_l", "l"),
}

BY = -2.22  # pilot's instrument panel face (station 2.22)
PANEL_Z = (0.70, 1.12)
PILOT_X = -0.10
PILOT_FLOOR = 0.25
PILOT_SEAT_S = 2.92
PASSAGE_FLOOR = 0.50  # crew walkway over the wing box
NOSE_FLOOR = -0.30
RADIO_FLOOR = -0.12
YOKE = (PILOT_X, -2.52, PILOT_FLOOR)
PEDALS = (PILOT_X, -2.30, 0.36)
WHEEL_R = 0.17
WHEEL_TILT = 20.0

INSIDE = []  # mesh nodes that build.py checks against the fuselage skin
EQUIP = []
LAMPS = []


def inside_static(name, mesh, parent="Cockpit", **kw):
    G.static(name, parent, mesh, **kw)
    INSIDE.append(name)
    return name


def _clear_hw(s0, s1, z0, z1, margin):
    """Largest half width that stays inside the skin over a station range and height range."""
    hw = 9.0
    for k in range(9):
        s = s0 + (s1 - s0) * k / 8
        for j in range(5):
            hw = min(hw, G.fus_x_at(s, z0 + (z1 - z0) * j / 4))
    return hw - margin


def _scale_extras(key, n=9):
    scale, quantity, unit = SCALES[key]
    v0, c0 = scale[0]
    v1, c1 = scale[-1]
    pts = []
    for k in range(n):
        v = v0 + (v1 - v0) * k / (n - 1)
        c = c0 + (c1 - c0) * (v - v0) / (v1 - v0)
        pts.append({"value": round(v, 6), "angle_deg": round(-(c - c0), 6)})
    return {"instrument": {"quantity": quantity, "unit": unit, "axis": "Z", "wraps": False,
                           "scale": pts}}


def _gauge(name, key, cx, cz, r, by=BY, card=False):
    """Round instrument in a panel whose face is the plane y = by, looking aft."""
    uv = G.MUST["uv_dials"][key]
    yf = by - 0.006
    body = merge([
        mk.tube((cx, by + 0.03, cz), (cx, yf + 0.001, cz), r * 1.04, 24, "Mat_Black"),
        mk.torus((cx, yf - 0.002, cz), (0, 1, 0), r * 1.04, r * 0.08, 28, 6, "Mat_Steel_Dark"),
        mk.disc((cx, yf, cz), (0, -1, 0), r, 32, "Mat_Dials", uv),
        mk.disc((cx, yf - 0.009, cz), (0, -1, 0), r, 24, "Mat_Glass"),
    ])
    G.node(name, "Cockpit", "mesh", origin=(cx, yf, cz), mesh=body, keep_normals=True, lod=False)
    o = (cx, yf - 0.004, cz)
    if card:
        # compass: the whole card turns behind a fixed lubber line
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
    tail = mk.vadd(o, mk.vmul(d, -r * 0.22))
    nd = mk.Mesh("Mat_Needle_White")
    nd.v = [mk.vadd(tail, mk.vmul(side, w)), mk.vadd(tail, mk.vmul(side, -w)),
            mk.vadd(tip, mk.vmul(side, -w * 0.3)), mk.vadd(tip, mk.vmul(side, w * 0.3))]
    nd.face((0, 3, 2, 1))
    nd.add(mk.disc((cx, o[1] - 0.001, cz), (0, -1, 0), r * 0.10, 10, "Mat_Black"))
    G.node(name + "_Needle", name, origin=o, extras=_scale_extras(key))
    G.node(name + "_Needle_Mesh", name + "_Needle", "mesh", origin=o, mesh=nd, keep_normals=True,
           lod=False)


def _frame_ring(s, inset, r, mat, eta0=0.0, eta1=1.0):
    pts = []
    for e in [eta0 + (eta1 - eta0) * k / 16 for k in range(17)]:
        zt, zb = G.fus_zt(s), G.fus_zb(s)
        z = zb + (zt - zb) * e
        hw = G.fus_hw_eta(s, e)
        zc = (zt + zb) / 2
        d = math.hypot(hw, (z - zc)) or 1.0
        pts.append((hw - inset * hw / d, -s, z - inset * (z - zc) / d))
    ring = pts + [(-x, y, z) for x, y, z in reversed(pts[1:-1])]
    return mk.polytube(ring + ring[:2], r, 6, mat, caps=False)


def _floor(name, s0, s1, z, margin=0.02, mat="Mat_Floor"):
    hw = _clear_hw(s0, s1, z - 0.01, z + 0.01, margin)
    inside_static(name, mk.box((0.0, -(s0 + s1) / 2, z), (2 * hw, s1 - s0, 0.02), mat))
    return hw


def _seat(name, s, x, z, back=True, w=0.40):
    parts = [mk.box((x, -s, z), (w, 0.40, 0.05), "Mat_Leather_Brown")]
    if back:
        parts.append(mk.box((x, -s - 0.20, z + 0.30), (w, 0.05, 0.55), "Mat_Leather_Brown"))
    parts.append(mk.tube((x, -s, z - 0.02), (x, -s, z - 0.30), 0.025, 8, "Mat_Steel_Dark"))
    m = merge(parts)
    inside_static(name, m)
    EQUIP.append(name)


def _gun(name, mount, direction, length=1.05):
    """wz.37 / Vickers F type gun on a flexible mount: barrel, receiver, drum, spade grips."""
    d = mk.vnorm(direction)
    back = mk.vadd(mount, mk.vmul(d, -0.35))
    muzzle = mk.vadd(mount, mk.vmul(d, length - 0.35))
    up = (0.0, 0.0, 1.0)
    parts = [
        mk.tube(mk.vadd(mount, mk.vmul(d, 0.20)), muzzle, 0.014, 10, "Mat_Steel_Dark"),
        mk.tube(mk.vadd(mount, mk.vmul(d, 0.20)), mk.vadd(mount, mk.vmul(d, 0.45)), 0.03, 10,
                "Mat_Steel_Dark"),
        mk.obox(back, mk.vadd(mount, mk.vmul(d, 0.22)), 0.07, 0.11, "Mat_Steel_Dark", up=up),
        mk.tube(mk.vadd(mk.vadd(mount, mk.vmul(d, -0.08)), (0, 0, 0.065)),
                mk.vadd(mk.vadd(mount, mk.vmul(d, -0.08)), (0, 0, 0.115)), 0.12, 18, "Mat_Black"),
        mk.torus(mk.vadd(mk.vadd(mount, mk.vmul(d, 0.30)), (0, 0, 0.09)), d, 0.05, 0.003, 14, 4,
                 "Mat_Steel_Dark"),
        mk.tube(mount, mk.vadd(mount, (0, 0, -0.12)), 0.02, 8, "Mat_Steel_Dark"),
    ]
    side = mk.vnorm(mk.vcross(d, up))
    for sx in (-1.0, 1.0):
        g0 = mk.vadd(back, mk.vmul(side, 0.05 * sx))
        parts.append(mk.tube(g0, mk.vadd(g0, mk.vmul(d, -0.10)), 0.014, 8, "Mat_Wood"))
    gm = merge(parts)
    G.pivot(name, "Cockpit", mount, gm, lod=False, extras={"mount": {
        "kind": "flexible_gun", "calibre_mm": 7.92, "type": "wz.37 / Vickers F",
        "rest_direction_m": [round(v, 6) for v in d]}})
    return name + "_Mesh"


def _panel_outline(s, z0, z1, margin):
    side = []
    for k in range(9):
        z = z0 + (z1 - z0) * k / 8
        side.append((G.fus_x_at(s, z) - margin, z))
    return side + [(-x, z) for x, z in reversed(side)]


def build_cockpit():
    # --- structure: formers, floors, walkway, wing box carry-through -----------------------------
    frames = []
    for s in (0.70, 1.30, 3.40, 4.20, 5.05, 5.40, 6.40, 6.80, 7.40, 8.10, 9.10, 9.80):
        frames.append(_frame_ring(s, 0.03, 0.014, "Mat_Interior", 0.0, 1.0))
    inside_static("Fuselage_Frames", merge(frames))
    _floor("Floor_Nose", 0.85, 1.95, NOSE_FLOOR)
    _floor("Floor_Pilot", 1.98, 3.30, PILOT_FLOOR)
    _floor("Floor_Walkway", 3.30, 6.90, PASSAGE_FLOOR, margin=0.15)
    _floor("Floor_Radio", 7.30, 9.10, RADIO_FLOOR)
    # steps between the levels
    steps = [mk.box((0.0, -1.97, (NOSE_FLOOR + PILOT_FLOOR) / 2), (0.40, 0.04, 0.53), "Mat_Floor"),
             mk.box((0.0, -6.95, 0.20), (0.40, 0.10, 0.02), "Mat_Floor"),
             mk.box((0.0, -7.15, 0.05), (0.40, 0.10, 0.02), "Mat_Floor")]
    inside_static("Steps", merge(steps))
    hw = _clear_hw(2.95, 6.30, -0.12, 0.42, 0.02)
    box = merge([mk.box((0.0, -4.62, 0.15), (2 * hw, 3.30, 0.52), "Mat_Interior")])
    inside_static("Wing_Box_Carry_Through", box)

    # --- fuel: 532 l under the pilot, 2 x 238 l in the wing roots, 2 x 119 l behind the engines --
    thw = _clear_hw(2.00, 2.90, -0.36, 0.20, 0.03)
    inside_static("Fuel_Tank_Fuselage", mk.box((0.0, -2.45, -0.08), (2 * thw, 0.88, 0.54),
                                               "Mat_Alu"))
    litres = {"fuselage": 2 * thw * 0.88 * 0.54 * 1000.0}
    s0, s1 = 3.00, 3.62
    wt = []
    for x0, x1 in ((0.62, 1.70),):
        zc = G.chord_line_z((x0 + x1) / 2, (s0 + s1) / 2)
        zt = min(G.wing_surface_z(x, s, True) for x in (x0, x1) for s in (s0, s1)) - 0.02
        zb = max(G.wing_surface_z(x, s, False) for x in (x0, x1) for s in (s0, s1)) + 0.02
        wt.append(mk.box(((x0 + x1) / 2, -(s0 + s1) / 2, (zt + zb) / 2),
                         (x1 - x0, s1 - s0, zt - zb), "Mat_Alu"))
        litres["wing_each"] = (x1 - x0) * (s1 - s0) * (zt - zb) * 1000.0
        del zc
    wtm = merge(wt)
    G.static("Fuel_Tank_Wing_R", "Exterior", wtm)
    G.static("Fuel_Tank_Wing_L", "Exterior", wtm.mirrored_x())
    nt = mk.tube((G.NAC_X, -3.85, 0.18), (G.NAC_X, -4.45, 0.18), 0.27, 16, "Mat_Alu")
    G.static("Fuel_Tank_Nacelle_R", "Exterior", nt)
    G.static("Fuel_Tank_Nacelle_L", "Exterior", nt.mirrored_x())
    litres["nacelle_each"] = math.pi * 0.27 ** 2 * 0.60 * 1000.0
    G.MUST["tank_litres"] = litres
    G.MUST["fuel_tank_nodes"] = ["Fuel_Tank_Fuselage", "Fuel_Tank_Wing_L", "Fuel_Tank_Wing_R",
                                 "Fuel_Tank_Nacelle_L", "Fuel_Tank_Nacelle_R"]

    # --- fuselage bomb bay: 4 x 100/110 kg on the lower locks, racks, side walls ---------------
    a0 = G.BOMB_BAYS["Fwd"][0]
    a1 = G.BOMB_BAYS["Aft"][1]
    bombs, racks = [], []
    for s0 in (a0 + 0.03, 5.38):
        for x in (-0.125, 0.125):
            zc = -0.21
            bombs.append(G._bomb((x, -s0, zc), 0.86, 0.11))
            racks.append(mk.box((x, -(s0 + 0.45), zc + 0.15), (0.05, 0.70, 0.04), "Mat_Steel_Dark"))
            for ds in (0.25, 0.65):
                racks.append(mk.tube((x, -(s0 + ds), zc + 0.13), (x, -(s0 + ds), zc + 0.10), 0.012,
                                     6, "Mat_Steel"))
    inside_static("Bombs_Fuselage", merge(bombs))
    inside_static("Bomb_Racks", merge(racks))
    EQUIP.append("Bomb_Racks")
    walls = []
    for sx in (-1.0, 1.0):
        x = sx * (_clear_hw(a0, a1, -0.33, -0.15, 0.04))
        walls.append(mk.box((x, -(a0 + a1) / 2, -0.24), (0.01, a1 - a0, 0.18), "Mat_Interior"))
    inside_static("Bomb_Bay_Walls", merge(walls))

    # --- commander / bomb aimer / nose gunner ----------------------------------------------------
    _seat("Seat_Commander", 1.35, 0.0, NOSE_FLOOR + 0.30, back=False)
    sight = merge([
        mk.box((0.0, -0.62, -0.05), (0.16, 0.22, 0.20), "Mat_Black"),
        mk.tube((0.0, -0.62, -0.15), (0.0, -0.62, -0.24), 0.05, 12, "Mat_Steel_Dark"),
        mk.tube((0.0, -0.68, 0.05), (0.0, -0.76, 0.17), 0.025, 10, "Mat_Black"),
    ])
    inside_static("Bombsight_FK_wz38", sight)
    EQUIP.append("Bombsight_FK_wz38")
    table = mk.box((0.20, -1.15, 0.05), (0.14, 0.40, 0.02), "Mat_Wood")
    inside_static("Navigator_Table", table)
    _gauge("Instr_Altimeter_Commander", "alt", -0.22, 0.20, 0.035, by=-1.45)
    _gauge("Instr_ASI_Commander", "asi", -0.12, 0.20, 0.035, by=-1.45)
    inside_static("Commander_Panel", mk.box((-0.17, -1.455, 0.20), (0.22, 0.01, 0.09), "Mat_Black"))
    lever = merge([mk.tube((0.18, -1.30, 0.0), (0.18, -1.30, 0.15), 0.008, 6, "Mat_Steel"),
                   mk.sphere((0.18, -1.30, 0.16), 0.016, 8, 6, "Mat_Black")])
    G.pivot("Ctl_Bomb_Release", "Cockpit", (0.18, -1.30, 0.0), lever, lod=False, extras={
        "control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 40.0, "rest": 0.0,
                    "detents": [0.0, 40.0], "positive": "lever_aft_releases"}})
    guns = [_gun("Gun_Nose", (0.0, -0.72, 0.28), (0.0, 1.0, -0.05), 0.95)]

    # --- pilot -----------------------------------------------------------------------------------
    seat = merge([
        mk.box((PILOT_X, -PILOT_SEAT_S, 0.58), (0.42, 0.42, 0.06), "Mat_Leather_Brown"),
        mk.box((PILOT_X, -PILOT_SEAT_S - 0.22, 0.90), (0.42, 0.05, 0.62), "Mat_Leather_Brown"),
        mk.box((PILOT_X, -PILOT_SEAT_S, 0.41), (0.36, 0.36, 0.32), "Mat_Steel_Dark"),
    ])
    inside_static("Seat_Pilot", seat)
    EQUIP.append("Seat_Pilot")
    outline = _panel_outline(-BY, *PANEL_Z, 0.04)
    inside_static("Instrument_Panel", mk.plate(outline, 0.014, "Mat_Black",
                                               origin=(0.0, BY + 0.007, 0.0), u=(1, 0, 0),
                                               v=(0, 0, 1)))
    EQUIP.append("Instrument_Panel")
    zr1, zr2 = 1.02, 0.84
    r = 0.040
    _gauge("Instr_ASI", "asi", -0.26, zr1, r)
    _gauge("Instr_Altimeter", "alt", -0.16, zr1, r)
    _gauge("Instr_Turn", "turn", -0.06, zr1, r)
    _gauge("Instr_VSI", "vsi", 0.04, zr1, r)
    _gauge("Instr_Compass", "compass", -0.16, zr2, r, card=True)
    _gauge("Instr_Fuel", "fuel", -0.26, zr2, r * 0.85)
    _gauge("Instr_RPM_1", "rpm", 0.14, zr1, r)
    _gauge("Instr_RPM_2", "rpm", 0.24, zr1, r)
    _gauge("Instr_Boost_1", "boost", 0.14, zr2, r * 0.85)
    _gauge("Instr_Boost_2", "boost", 0.24, zr2, r * 0.85)
    _gauge("Instr_OilTemp_1", "oilt", -0.06, zr2, r * 0.75)
    _gauge("Instr_OilTemp_2", "oilt", 0.04, zr2, r * 0.75)
    rp = G.MUST["uv_dials"]["placard"]
    yp = BY - 0.0008
    G.static("Placard_Data", "Cockpit", mk.quad(
        (0.10, yp, 0.73), (0.30, yp, 0.73), (0.30, yp, 0.77), (0.10, yp, 0.77),
        mat="Mat_Dials", uvs=((rp[0], rp[1]), (rp[2], rp[1]), (rp[2], rp[3]), (rp[0], rp[3]))),
        keep_normals=True, lod=False)

    # gear position lamps (green = down) under the panel, left and right engine
    for side, x in (("L", -0.05), ("R", 0.05)):
        name = f"Lamp_Gear_{side}"
        G.static(name, "Cockpit", mk.sphere((x, BY - 0.01, 0.75), 0.009, 8, 6, "Mat_Lamp_Green"),
                 lod=False)
        LAMPS.append({"node": name, "colour": "green", "meaning": f"main gear {side} down and locked"})

    def rotary(name, cx, cz, rect, positions):
        o = (cx, BY - 0.004, cz)
        G.static(name + "_Plate", "Cockpit", merge([
            mk.disc((cx, BY - 0.0012, cz), (0, -1, 0), 0.022, 20, "Mat_Dials", rect)]),
            keep_normals=True, lod=False)
        handle = merge([
            mk.obox((o[0], o[1] - 0.004, o[2] - 0.006), (o[0], o[1] - 0.004, o[2] + 0.020), 0.007,
                    0.005, "Mat_Black", up=(0, 1, 0)),
            mk.tube(o, (o[0], o[1] - 0.008, o[2]), 0.007, 10, "Mat_Black")])
        G.pivot(name, "Cockpit", o, handle, lod=False,
                extras={"positions": positions, "axis": "Z", "unit": "deg"})

    mag = [{"name": "0", "angle_deg": 0.0}, {"name": "1", "angle_deg": -45.0},
           {"name": "2", "angle_deg": -90.0}, {"name": "1+2", "angle_deg": -135.0}]
    rotary("Sw_Magneto_1", 0.33, 1.00, G.MUST["uv_dials"]["plate_magneto"], mag)
    rotary("Sw_Magneto_2", 0.33, 0.90, G.MUST["uv_dials"]["plate_magneto"], mag)
    rotary("Sw_Nav_Lights", -0.33, 0.95, G.MUST["uv_dials"]["plate_lights"],
           [{"name": "OFF", "angle_deg": 0.0}, {"name": "ON", "angle_deg": -90.0}])

    # control column with the hand wheel (yoke), rudder pedals
    p = YOKE
    a = math.radians(6.0)
    upv = (0.0, -math.sin(a), math.cos(a))
    top = mk.vadd(p, mk.vmul(upv, 0.72))
    col = merge([mk.tube(p, top, 0.022, 10, "Mat_Steel_Dark"),
                 mk.tube((p[0] - 0.06, p[1], p[2] + 0.03), (p[0] + 0.06, p[1], p[2] + 0.03), 0.025,
                         10, "Mat_Steel")])
    G.pivot("Ctl_Yoke", "Cockpit", p, col, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -15.0, "max": 15.0, "rest": 0.0, "detents": [],
        "positive": "column_aft"}})
    t = math.radians(WHEEL_TILT)
    w = (0.0, -math.cos(t), math.sin(t))
    x = (1.0, 0.0, 0.0)
    z = mk.vcross(x, w)
    hub = mk.vadd(top, mk.vmul(w, 0.03))
    wheel = merge([
        mk.torus(hub, w, WHEEL_R, 0.014, 36, 8, "Mat_Black"),
        mk.tube(top, mk.vadd(hub, mk.vmul(w, 0.012)), 0.03, 12, "Mat_Steel"),
    ] + [mk.obox(hub, mk.vadd(hub, mk.vmul(dd, WHEEL_R)), 0.018, 0.008, "Mat_Steel_Dark", up=w)
         for dd in (x, mk.vmul(x, -1.0), mk.vmul(z, -1.0))])
    G.pivot("Ctl_Yoke_Wheel", "Ctl_Yoke", top, wheel, hinge_axes=(x, w, z), lod=False,
            extras={"control": {"axis": "Y", "unit": "deg", "min": -90.0, "max": 90.0,
                                "rest": 0.0, "detents": [], "positive": "wheel_top_left"}})
    pd = []
    for sx in (-1.0, 1.0):
        pd.append(mk.box((PEDALS[0] + sx * 0.16, PEDALS[1], PEDALS[2]), (0.09, 0.03, 0.16),
                         "Mat_Steel_Dark"))
        pd.append(mk.tube((PEDALS[0] + sx * 0.16, PEDALS[1] - 0.02, PEDALS[2] - 0.06),
                          (PEDALS[0], PEDALS[1] - 0.02, PEDALS[2] - 0.06), 0.012, 6, "Mat_Steel"))
    G.pivot("Ctl_Rudder_Pedals", "Cockpit", PEDALS, merge(pd), lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -20.0, "max": 20.0, "rest": 0.0, "detents": [],
        "positive": "right_foot_forward"}})
    G.point("Pt_Hand_R", (PILOT_X + WHEEL_R * 0.9, hub[1], hub[2]), parent="Cockpit")

    # engine controls on the left console: throttles, propeller pitch; trim wheel
    qs, qx, qz = 2.55, -(G.fus_x_at(2.55, 0.85) - 0.10), 0.85
    inside_static("Throttle_Quadrant", mk.box((qx, -qs, qz - 0.04), (0.10, 0.22, 0.08),
                                              "Mat_Black"))
    EQUIP.append("Throttle_Quadrant")

    def lever(name, dx, mat, positive, rng):
        o = (qx + dx, -qs, qz)
        ln = 0.14
        a = math.radians(20.0)
        tip = (o[0], o[1] + ln * math.sin(a), o[2] + ln * math.cos(a))
        m = merge([mk.obox(o, tip, 0.008, 0.004, "Mat_Steel", up=(1, 0, 0)),
                   mk.sphere(tip, 0.014, 10, 8, mat)])
        G.pivot(name, "Cockpit", o, m, lod=False, extras={"control": {
            "axis": "X", "unit": "deg", "min": rng[0], "max": rng[1], "rest": 0.0, "detents": [],
            "positive": positive}})
        return tip

    tip = lever("Ctl_Throttle_1", -0.03, "Mat_Black", "lever_aft_closes", (-50.0, 0.0))
    lever("Ctl_Throttle_2", -0.01, "Mat_Black", "lever_aft_closes", (-50.0, 0.0))
    lever("Ctl_Pitch_1", 0.02, "Mat_Lamp_Red", "lever_aft_coarse", (-40.0, 0.0))
    lever("Ctl_Pitch_2", 0.04, "Mat_Lamp_Red", "lever_aft_coarse", (-40.0, 0.0))
    G.point("Pt_Hand_L", tip, parent="Cockpit")
    to = (qx + 0.02, -2.80, 0.70)
    tw = merge([mk.torus(to, (1, 0, 0), 0.09, 0.012, 24, 6, "Mat_Black"),
                mk.tube(mk.vadd(to, (-0.02, 0, 0)), mk.vadd(to, (0.02, 0, 0)), 0.02, 8, "Mat_Steel")])
    G.pivot("Ctl_Trim_Elevator", "Cockpit", to, tw, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -720.0, "max": 720.0, "rest": 0.0, "detents": [],
        "positive": "nose_down"}})
    # flaps and gear selectors on the right console
    rx = G.fus_x_at(2.60, 0.80) - 0.10
    inside_static("Selector_Box", mk.box((rx, -2.60, 0.76), (0.08, 0.20, 0.08), "Mat_Black"))
    for name, dy, pos, rng, mat in (("Ctl_Flaps", 0.05, "lever_aft_lowers", (0.0, 60.0),
                                     "Mat_Steel"),
                                    ("Ctl_Gear", -0.05, "lever_up_retracts", (0.0, 1.0),
                                     "Mat_Lamp_Red")):
        o = (rx, -2.60 + dy, 0.80)
        m = merge([mk.tube(o, (o[0], o[1], o[2] + 0.12), 0.007, 6, "Mat_Steel"),
                   mk.box((o[0], o[1], o[2] + 0.13), (0.03, 0.02, 0.02), mat)])
        ex = {"axis": "X", "unit": "deg" if name == "Ctl_Flaps" else "position",
              "min": rng[0], "max": rng[1], "rest": 0.0, "positive": pos,
              "detents": [0.0, 25.0, 45.0, 60.0] if name == "Ctl_Flaps" else [0.0, 1.0]}
        G.pivot(name, "Cockpit", o, m, lod=False, extras={"control": ex})

    # --- upper rear gunner: folding seat, two flare bombs above the floor ------------------------
    _seat("Seat_Gunner", 6.62, 0.0, PASSAGE_FLOOR + 0.35, back=False, w=0.34)
    guns.append(_gun("Gun_Upper", (0.0, -6.55, 1.24), (0.0, -1.0, 0.10), 1.0))
    fl = []
    for sx in (-1.0, 1.0):
        x = sx * (_clear_hw(6.0, 6.5, PASSAGE_FLOOR + 0.02, PASSAGE_FLOOR + 0.25, 0.14))
        fl.append(G._bomb((x, -5.95, PASSAGE_FLOOR + 0.12), 0.55, 0.07, "Mat_Bomb_Flare"))
    inside_static("Flare_Bombs", merge(fl))

    # --- radio operator / lower gunner: Philips N1L/L set, seat, ventral gun --------------------
    radio = merge([
        mk.box((-0.25, -7.80, 0.30), (0.14, 0.40, 0.30), "Mat_Radio"),
        mk.box((-0.25, -7.80, 0.55), (0.14, 0.34, 0.18), "Mat_Radio"),
        mk.box((-0.17, -7.80, 0.35), (0.01, 0.30, 0.20), "Mat_Black"),
    ])
    inside_static("Radio_N1L", radio)
    EQUIP.append("Radio_N1L")
    _seat("Seat_Radio", 7.95, 0.0, RADIO_FLOOR + 0.35, w=0.36)
    guns.append(_gun("Gun_Lower", (0.0, -8.95, -0.02), (0.0, -1.0, -0.25), 0.95))
    G.MUST["gun_nodes"] = guns
    G.MUST["equipment_nodes"] = list(EQUIP)
    G.MUST["lamps"] = LAMPS
    G.MUST["crew_cg"] = (0.0, -4.63, 0.49)
    for n in ("Seat_Commander", "Seat_Gunner", "Seat_Radio"):
        assert n in G.NODES
