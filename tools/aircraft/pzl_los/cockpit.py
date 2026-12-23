"""Pilot's station of the PZL.37B Łoś (pzl_los): instrument panel, four-spoke yoke, levers, seat.

The panel follows the photograph of an original (photo_airwar_cockpit_panel.jpg): three plates under the arch of the
fuselage frame; the places, sizes and scales of the dials are read on it. What the photograph does not show is marked
[assumed]. One pilot sits on the centreline. Same frame as geom.py; the other stations are in cabin.py.
"""

import math

import geom as G
import geom_body as B
from lib import meshkit as mk
from lib.meshkit import lerp, merge

PANEL_S = 2.40
BY = -PANEL_S
FLOOR = -0.36
SEAT_S, SEAT_Z = 3.17, 0.02
EYE = (0.0, -2.99, 0.86)
PX, PX0, PZ0 = 0.0008, 548.0, 0.812  # scale of the photograph, m per pixel; its pixel of the centreline, height of its top edge


def at_px(px, py):
    return (px - PX0) * PX, PZ0 - py * PX


def lin(v0, v1, a0=-145.0, a1=145.0):
    return [(float(v0), a0), (float(v1), a1)]


# face: (scale as (value, clock degrees), labelled marks, small step, legends, divisor of the figures)
FACES = {
    "asi": ([(0.0, -180.0), (160.0, -165.0), (600.0, 165.0)], [160, 220, 260, 300, 340, 380, 420, 460, 500, 540, 600], 20, ("SZYBKOŚĆ", "KM/G"), 10),
    "alt": ([(0.0, 0.0), (5000.0, 360.0)], range(0, 5000, 1000), 100, ("WYSOKOŚĆ", "KM"), 1000),
    "vsi": ([(-16.0, -270.0), (16.0, 90.0)], [-12, -8, -4, 0, 4, 8, 12, 16], 1, ("WARIOMETR", "M/SEK"), 1),
    "vac": (lin(0, 15), [0, 3, 6, 9, 12, 15], 1, ("PODCIŚNIENIE", "CM HG"), 1),
    "boost": (lin(40, 120), [40, 60, 80, 100, 120], 2, ("ŁADOWANIE", "CM HG"), 1),
    "rpm": ([(0.0, -140.0), (600.0, -120.0), (3000.0, 130.0)], [600, 1000, 1400, 1800, 2200, 2600, 3000], 100, ("U/MIN", "X100"), 100),
    "air": ([(-40.0, -125.0), (0.0, 0.0), (50.0, 165.0)], [-40, -30, -20, -10, 0, 10, 20, 30, 40, 50], 2, ("TEMP.",), 1),
    "clock": ([(0.0, 0.0), (12.0, 360.0)], range(1, 13), 0.2, (), 1),
    "fuel": (lin(0, 1250), [0, 250, 500, 750, 1000, 1250], 50, ("PALIWO", "X10 L"), 10),
    "flap": ([(0.0, -90.0), (60.0, 0.0)], [0, 25, 45, 60], 5, ("KLAPY",), 1),
}
# the combined gauge of an engine: oil temperature round the top, oil pressure left, fuel pressure right [photo]
ENGINE_FACE = {"oil_temperature": [(0.0, -78.0), (120.0, 78.0)], "oil_pressure": [(0.0, -165.0), (8.0, -100.0)], "fuel_pressure": [(0.0, 165.0), (0.5, 100.0)]}
DRAWN = ("engine", "compass_tape", "horizon", "turn", "clino", "blank")  # faces textures.py draws one by one
INSIDE = []  # mesh nodes that build.py checks against the fuselage skin
EQUIP = []
LAMPS = []
SCREWS = []


def inside_static(name, mesh, equip=False, **kw):
    G.static(name, "Cockpit", mesh, **kw)
    INSIDE.append(name)
    if equip:
        EQUIP.append(name)
    return name


def _table(pts, n=9):
    c0 = pts[0][1]
    if len(pts) == 2:
        (v0, a0), (v1, a1) = pts
        pts = [(lerp(v0, v1, k / (n - 1)), lerp(a0, a1, k / (n - 1))) for k in range(n)]
    return [{"value": round(v, 6), "angle_deg": round(-(a - c0), 6)} for v, a in pts]


def _instrument(quantity, unit, scale, wraps=False, axis="Z", **more):
    return {"instrument": {"quantity": quantity, "unit": unit, "axis": axis, "wraps": wraps, "scale": scale, **more}}


def _case(name, face, x, z, r, y=BY, screws=3):
    """Dial with its rim, glass and screws; returns the point where a needle turns."""
    yf = y - 0.005
    uv = G.MUST["uv_dials"][face]
    G.node(name, "Cockpit", "mesh", origin=(x, yf, z), keep_normals=True, lod=False, mesh=merge([
        mk.lathe([(r * 1.16, 0.006), (r * 1.16, -0.002), (r * 1.11, -0.0055), (r * 1.01, -0.0055), (r * 0.99, 0.001)], (x, yf, z), (0, 1, 0), 32, "Mat_Black"),
        mk.disc((x, yf - 0.0002, z), (0, -1, 0), r, 32, "Mat_Dials", uv), mk.disc((x, yf - 0.0066, z), (0, -1, 0), r * 1.01, 24, "Mat_Glass_Dial")]))
    for k in range(screws):
        a = math.radians(90 + 360 * k / screws)
        SCREWS.append(mk.tube((x + 1.32 * r * math.cos(a), y - 0.0002, z + 1.32 * r * math.sin(a)), (x + 1.32 * r * math.cos(a), y - 0.0022, z + 1.32 * r * math.sin(a)), 0.0036, 8, "Mat_Steel_Dark"))
    return (x, yf - 0.0022, z)


def _needle(o, r, c0, length=0.86, width=0.045, lift=0.0, mat="Mat_Needle_White", tail=0.22):
    o = (o[0], o[1] - lift, o[2])
    a = math.radians(c0)
    d, side = (math.sin(a), 0.0, math.cos(a)), (math.cos(a), 0.0, -math.sin(a))
    p = lambda t, k: mk.vadd(o, mk.vadd(mk.vmul(d, r * t), mk.vmul(side, r * width * k)))
    m = mk.Mesh(mat)
    m.v = [p(-tail, 0.9), p(-tail, -0.9), p(length * 0.78, -0.7), p(length, 0.0), p(length * 0.78, 0.7)]
    m.face((0, 1, 2, 3, 4))
    return o, merge([m, mk.disc((o[0], o[1] - 0.0004, o[2]), (0, -1, 0), r * 0.085, 10, "Mat_Black")])


def _pointer(node, body, o, mesh, extras):
    G.node(node, body, origin=o, extras=extras)
    G.node(node + "_Mesh", node, "mesh", origin=o, mesh=mesh, keep_normals=True, lod=False)


def gauge(name, face, px, py, rpx, needles, y=BY):
    """needles: [(suffix, quantity, unit, more)]."""
    x, z = at_px(px, py)
    r = rpx * PX
    o = _case(name, face, x, z, r, y)
    pts = FACES[face][0]
    for i, (suffix, quantity, unit, more) in enumerate(needles):
        oo, m = _needle(o, r, pts[0][1], lift=0.0007 * i, length=more.get("length", 0.86), width=more.get("width", 0.045))
        full = _instrument(quantity, unit, more.get("scale", _table(pts)), more.get("wraps", False))
        _pointer(f"{name}_{suffix}", name, oo, m, full)


def _turns(top):
    return [{"value": 0.0, "angle_deg": 0.0}, {"value": top / 2, "angle_deg": -180.0}, {"value": top, "angle_deg": -360.0}]


def panel_top(x):
    return 0.806 - 0.205 * (abs(x) / 0.415) ** 2.2


def _plates():
    """Left, middle and right plate of the panel under the arch of the frame."""
    def plate(xs, low, y, t=0.004):
        top = [(x, panel_top(x)) for x in xs]
        return mk.plate(low + top[::-1], t, "Mat_Panel", origin=(0.0, y + t / 2, 0.0), u=(1, 0, 0), v=(0, 0, 1))
    left = plate([lerp(-0.415, -0.139, k / 14) for k in range(15)], [(-0.405, 0.42), (-0.36, 0.385), (-0.150, 0.385), (-0.139, 0.40)], BY + 0.012)
    mid = plate([lerp(-0.134, 0.134, k / 14) for k in range(15)], [(-0.134, 0.560), (0.134, 0.560)], BY)
    right = plate([lerp(0.139, 0.415, k / 14) for k in range(15)], [(0.139, 0.575), (0.405, 0.575)], BY + 0.012)
    # the frame behind: stiffeners and the arch, edge trim over it
    xs = [lerp(-0.43, 0.43, k / 36) for k in range(37)]
    arch = G.ribbon([(x, BY + 0.018, panel_top(x) + 0.020) for x in xs], [(0.0, -1.0, 0.0)] * 37, 0.050, 0.006, "Mat_Interior")
    pad = mk.polytube([(x, BY - 0.012, panel_top(x) + 0.014) for x in xs], 0.012, 8, "Mat_Leather")
    posts = [mk.obox((sx * 0.1365, BY + 0.030, 0.30), (sx * 0.1365, BY + 0.030, panel_top(0.1365)), 0.022, 0.030, "Mat_Interior", up=(0, 1, 0)) for sx in (-1, 1)]
    inside_static("Instrument_Panel", merge([left, mid, right, arch, *posts]), True)
    inside_static("Panel_Pad", pad)
    lower = [mk.polytube([(-0.40, BY + 0.03, 0.40), (-0.42, BY - 0.02, 0.20), (-0.44, BY - 0.05, -0.10)], 0.014, 8, "Mat_Interior"),
             mk.polytube([(0.40, BY + 0.03, 0.58), (0.44, BY - 0.02, 0.30), (0.45, BY - 0.05, -0.10)], 0.014, 8, "Mat_Interior"),
             mk.tube((-0.44, BY + 0.03, 0.30), (0.44, BY + 0.03, 0.30), 0.012, 8, "Mat_Interior")]
    for k in range(7):  # the plaited cables that leave the left plate [photo]
        lower.append(mk.polytube([(-0.170 - 0.012 * k, BY + 0.004, 0.40), (-0.18 - 0.010 * k, BY - 0.015, 0.34 - 0.006 * k), (-0.30 - 0.006 * k, BY - 0.03, 0.28 - 0.007 * k), (-0.43, BY - 0.02, 0.22 - 0.009 * k)],
                                  0.0048, 6, "Mat_Webbing" if k % 2 else "Mat_Alu"))
    inside_static("Panel_Frame", merge(lower), lod=False)


def _panel():
    _plates()
    back = BY + 0.012
    N = lambda q, u, **m: ("Needle", q, u, m)
    gauge("Instr_Vacuum", "vac", 343, 92, 36, [N("suction_cmhg", "cmHg")], back)
    gauge("Instr_Boost_1", "boost", 248, 167, 36, [N("manifold_pressure_cmhg_1", "cmHg")], back)
    gauge("Instr_Boost_2", "boost", 335, 175, 36, [N("manifold_pressure_cmhg_2", "cmHg")], back)
    gauge("Instr_Tachometer_1", "rpm", 190, 262, 43, [N("engine_rpm_1", "1/min")], back)
    gauge("Instr_Tachometer_2", "rpm", 292, 265, 43, [N("engine_rpm_2", "1/min")], back)
    for i, px, py in ((1, 113, 362), (2, 217, 365)):
        x, z = at_px(px, py)
        r = 44 * PX
        name = f"Instr_Engine_{i}"
        o = _case(name, "engine", x, z, r, back)
        for k, (key, unit, ln) in enumerate((("oil_temperature", "C", 0.88), ("oil_pressure", "kg/cm2", 0.62), ("fuel_pressure", "kg/cm2", 0.62))):
            pts = ENGINE_FACE[key]
            oo, m = _needle(o, r, pts[0][1], length=ln, lift=0.0007 * k, tail=0.0)
            _pointer(f"{name}_{key.title()}", name, oo, m, _instrument(f"{key}_{i}", unit, _table(pts)))
    gauge("Instr_Air_Temperature", "air", 97, 458, 44, [N("air_temperature_c", "C")], back)
    gauge("Instr_Clock", "clock", 205, 467, 36, [("Hour", "clock_hours", "h", dict(length=0.55, width=0.07, wraps=True, scale=_turns(12.0))),
                                                 ("Minute", "clock_minutes", "min", dict(wraps=True, scale=_turns(60.0)))], back)
    gauge("Instr_Airspeed", "asi", 489, 202, 48, [N("airspeed_kmh", "km/h")])
    gauge("Instr_Variometer", "vsi", 767, 202, 43, [N("vertical_speed_ms", "m/s")], back)
    gauge("Instr_Altimeter", "alt", 876, 208, 44, [N("altitude_m", "m", wraps=True, scale=_turns(5000.0))], back)
    # the photograph shows an empty hole here: a fuel gauge and, in the cut-out of the left plate, the flap gauge [assumed]
    gauge("Instr_Fuel", "fuel", 785, 100, 40, [N("fuel_l", "l")], back)
    gauge("Instr_Flaps", "flap", 318, 400, 30, [N("flaps_deg", "deg")], back)
    _gyro()
    _horizon()
    _turn_and_bank()
    _clinometer()
    for side, px in (("L", 292), ("R", 318)):
        x, z = at_px(px, 455)
        nm = f"Lamp_Gear_{side}"
        G.static(nm, "Cockpit", mk.sphere((x, back - 0.004, z), 0.0065, 12, 8, "Mat_Lamp_Green"), lod=False)
        LAMPS.append({"node": nm, "colour": "green", "meaning": f"undercarriage leg {side} down"})
    x, z = at_px(344, 455)
    G.static("Lamp_Bomb_Doors", "Cockpit", mk.sphere((x, back - 0.004, z), 0.0065, 12, 8, "Mat_Lamp_Red"), lod=False)
    LAMPS.append({"node": "Lamp_Bomb_Doors", "colour": "red", "meaning": "bomb doors open"})
    G.static("Panel_Screws", "Cockpit", merge(SCREWS), keep_normals=True, lod=False)

    def placard(key, px, py, w, h, y):
        rp = G.MUST["uv_dials"][key]
        cx, cz = at_px(px, py)
        G.static(f"Placard_{key.capitalize()}", "Cockpit", mk.quad((cx - w / 2, y, cz - h / 2), (cx + w / 2, y, cz - h / 2), (cx + w / 2, y, cz + h / 2), (cx - w / 2, y, cz + h / 2),
                 "Mat_Dials", ((rp[0], rp[1]), (rp[2], rp[1]), (rp[2], rp[3]), (rp[0], rp[3]))), keep_normals=True, lod=False)
    placard("limits", 460, 290, 0.050, 0.030, BY - 0.0012)
    placard("serial", 955, 268, 0.052, 0.014, back - 0.0012)

    # box of switches on the edge of the left plate [photo]: magnetos, starters, lights [their order assumed]
    c = at_px(405, 385)
    box = [mk.box((c[0], BY - 0.012, c[1]), (0.060, 0.030, 0.105), "Mat_Black")]
    inside_static("Switch_Box", merge(box), True)
    for i, nm in enumerate(("Ignition_1", "Ignition_2", "Starter_1", "Starter_2", "Nav_Lights", "Landing_Light", "Pitot_Heat", "Panel_Light")):
        o = (c[0] - 0.015 + 0.030 * (i % 2), BY - 0.027, c[1] + 0.036 - 0.024 * (i // 2))
        lever = mk.tube(o, (o[0], o[1] - 0.016, o[2] - 0.007), 0.0022, 8, "Mat_Steel", 0.0036)
        G.static(f"Sw_{nm}_Plate", "Cockpit", mk.tube(mk.vadd(o, (0, 0.0005, 0)), mk.vadd(o, (0, -0.0035, 0)), 0.0060, 10, "Mat_Steel_Dark"), lod=False)
        G.pivot(f"Sw_{nm}", "Cockpit", o, lever, lod=False, extras={"positions": [{"name": "OFF", "angle_deg": 0.0}, {"name": "ON", "angle_deg": 48.0}], "axis": "X", "unit": "deg"})
    c = (0.0, -2.485, 0.905)  # magnetic compass on the frame of the windscreen [assumed]
    m = merge([mk.sphere(c, 0.026, 16, 10, "Mat_Black"), mk.box((0, c[1] - 0.023, c[2]), (0.028, 0.010, 0.013), "Mat_Steel_Dark"), mk.tube(c, (0, -2.47, panel_top(0) + 0.02), 0.006, 8, "Mat_Black")])
    inside_static("Compass_Magnetic", m)


def _gyro():
    """Directional gyro: a drum with the scale turns behind a window [photo: "7"]."""
    x, z = at_px(496, 92)
    r = 49 * PX
    name = "Instr_Gyro"
    o = _case(name, "blank", x, z, r)
    uv = G.MUST["uv_dials"]["compass_tape"]
    rd, h, n = r * 0.86, r * 0.30, 48
    drum = mk.Mesh("Mat_Dials")
    c = (x, o[1] + rd * 0.97, z)
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        for q in (-h, h):
            drum.v.append((c[0] + rd * math.sin(a), c[1] - rd * math.cos(a), c[2] + q))
    for k in range(n):
        u0, u1 = (lerp(uv[0], uv[2], v / n) for v in (k, k + 1))
        i = 2 * k
        drum.face((i, i + 2, i + 3, i + 1), None, ((u0, uv[1]), (u1, uv[1]), (u1, uv[3]), (u0, uv[3])))
    # seen from the seat the figures on the drum grow to the right: a turn to the right brings them round from there
    G.node(name + "_Card", name, origin=c, extras=_instrument("heading_deg", "deg", [{"value": 0.0, "angle_deg": 0.0}, {"value": 180.0, "angle_deg": -180.0}, {"value": 360.0, "angle_deg": -360.0}], True, "Y"))
    G.node(name + "_Card_Mesh", name + "_Card", "mesh", origin=c, mesh=drum, keep_normals=True, lod=False)
    mask = mk.Mesh("Mat_Black")
    y = o[1] - 0.0022
    for s in (-1.0, 1.0):  # segments above and below the window
        base = len(mask.v)
        a0 = math.asin(0.30)
        for k in range(13):
            a = lerp(a0, math.pi - a0, k / 12)
            mask.v.append((x + r * math.cos(a), y, z + s * r * math.sin(a)))
        f = list(range(base, base + 13))
        mask.face(f if s < 0 else f[::-1])
    G.static(name + "_Mask", "Cockpit", mask, keep_normals=True, lod=False)
    G.static(name + "_Mark", "Cockpit", mk.quad((x - 0.0006, y - 0.0003, z - h), (x + 0.0006, y - 0.0003, z - h), (x + 0.0006, y - 0.0003, z + h), (x - 0.0006, y - 0.0003, z + h), "Mat_Needle_White"), keep_normals=True, lod=False)
    # the dial must not hide the drum: only its rim stays
    m = G.NODES[name]["mesh"]
    keep = [i for i in range(len(m.f)) if (m.fm[i] or m.mat) != "Mat_Dials"]
    G.NODES[name]["mesh"] = G.subset(m, keep)


def _horizon():
    x, z = at_px(613, 250)
    r = 55 * PX
    name = "Instr_Horizon"
    o = _case(name, "horizon", x, z, r)
    turn = [{"value": -180.0, "angle_deg": -180.0}, {"value": 0.0, "angle_deg": 0.0}, {"value": 180.0, "angle_deg": 180.0}]
    G.node(name + "_Bank", name, origin=o, extras=_instrument("roll_deg", "deg", turn))
    mark = mk.Mesh("Mat_Needle_White")
    mark.v = [(x - 0.0022, o[1], z + r * 0.68), (x + 0.0022, o[1], z + r * 0.68), (x, o[1], z + r * 0.78)]
    mark.face((0, 1, 2))
    G.node(name + "_Bank_Mesh", name + "_Bank", "mesh", origin=o, mesh=mark, keep_normals=True, lod=False)
    b = (x, o[1] - 0.0006, z)
    G.node(name + "_Bar", name + "_Bank", origin=b, extras={"instrument": {"quantity": "pitch_deg", "unit": "deg", "axis": "Y", "travel": True, "wraps": False,
           "scale": [{"value": -40.0, "offset_m": round(r * 0.55, 6)}, {"value": 0.0, "offset_m": 0.0}, {"value": 40.0, "offset_m": round(-r * 0.55, 6)}]}})
    G.node(name + "_Bar_Mesh", name + "_Bar", "mesh", origin=b, keep_normals=True, lod=False, mesh=merge([mk.box((x, b[1], z + q), (r * 1.30, 0.0004, 0.0013), "Mat_Needle_White") for q in (-0.0021, 0.0021)]))
    y = o[1] - 0.0016
    G.static(name + "_Aeroplane", "Cockpit", merge([mk.box((x, y, z), (r * 0.80, 0.0004, 0.0017), "Mat_Needle_White"), mk.box((x, y, z + 0.0018), (0.004, 0.0004, 0.004), "Mat_Needle_White")]), lod=False)


def _turn_and_bank():
    x, z = at_px(632, 90)
    r = 43 * PX
    name = "Instr_Turn"
    o = _case(name, "turn", x, z, r)
    oo, m = _needle(o, r, 0.0, length=0.80, width=0.06, tail=0.0)
    _pointer(name + "_Needle", name, oo, m, _instrument("turn_rate_std", "1", [{"value": -2.0, "angle_deg": 60.0}, {"value": 0.0, "angle_deg": 0.0}, {"value": 2.0, "angle_deg": -60.0}]))
    c = (x, o[1] - 0.0012, z + r * 0.75)  # the ball rolls along a tube bent about this point
    G.node(name + "_Ball", name, origin=c, extras=_instrument("sideslip_ball", "1", [{"value": -1.0, "angle_deg": -21.0}, {"value": 0.0, "angle_deg": 0.0}, {"value": 1.0, "angle_deg": 21.0}]))
    G.node(name + "_Ball_Mesh", name + "_Ball", "mesh", origin=c, mesh=mk.disc((x, c[1], c[2] - r * 1.10), (0, -1, 0), r * 0.085, 14, "Mat_Black"), keep_normals=True, lod=False)


def _clinometer():
    """Upright tube with a column of liquid: the pitch attitude [photo: "8"]."""
    x, z = at_px(409, 215)
    w, h = 0.026, 0.112
    rp = G.MUST["uv_dials"]["clino"]
    y = BY - 0.004
    name = "Instr_Clinometer"
    G.node(name, "Cockpit", "mesh", origin=(x, y, z), keep_normals=True, lod=False, mesh=merge([
        mk.box((x, BY - 0.0005, z), (w + 0.006, 0.006, h + 0.006), "Mat_Alu"),
        mk.quad((x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2), "Mat_Dials", ((rp[0], rp[1]), (rp[2], rp[1]), (rp[2], rp[3]), (rp[0], rp[3]))),
        mk.tube((x + 0.0075, y - 0.002, z - h * 0.44), (x + 0.0075, y - 0.002, z + h * 0.44), 0.0026, 10, "Mat_Glass_Dial")]))
    b = (x + 0.0075, y - 0.0049, z)
    G.node(name + "_Column", name, origin=b, extras={"instrument": {"quantity": "pitch_deg", "unit": "deg", "axis": "Y", "travel": True, "wraps": False,
           "scale": [{"value": -20.0, "offset_m": -0.040}, {"value": 0.0, "offset_m": 0.0}, {"value": 20.0, "offset_m": 0.040}]}})
    G.node(name + "_Column_Mesh", name + "_Column", "mesh", origin=b, keep_normals=True, lod=False, mesh=mk.box(b, (0.0052, 0.0006, 0.0040), "Mat_Lamp_Red"))


def _smooth(pts, sub=5):
    out = []
    n = len(pts)
    for i in range(n - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (-p + 3 * q - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [pts[-1]]


def _yoke():
    """Column on the centreline; the wheel has two bent grips on four flat spokes [photo]."""
    foot = (0.0, -2.52, FLOOR + 0.05)
    top = (0.0, -2.60, 0.365)
    col = merge([mk.tube(foot, top, 0.033, 18, "Mat_Interior", 0.029), mk.tube((-0.06, foot[1], foot[2]), (0.06, foot[1], foot[2]), 0.030, 14, "Mat_Steel_Dark"),
                 mk.sphere(top, 0.040, 14, 10, "Mat_Steel_Dark"), mk.lathe([(0.012, -0.012), (0.036, -0.012), (0.036, -0.006), (0.031, -0.004), (0.031, 0.004), (0.036, 0.006), (0.036, 0.012), (0.012, 0.012)],
                                                                          (0.0, top[1] - 0.012, 0.225), (1, 0, 0), 24, "Mat_Steel_Dark")])
    col.smooth_angle = 40.0
    G.pivot("Ctl_Yoke", "Cockpit", foot, col, lod=False, extras=G.control("X", -14.0, 14.0, "yoke", "column_aft"))
    t = math.radians(20.0)
    w, x = (0.0, -math.cos(t), math.sin(t)), (1.0, 0.0, 0.0)
    u = (0.0, math.sin(t), math.cos(t))
    hub = mk.vadd(top, mk.vmul(w, 0.075))
    p = lambda a, b, c=0.0: mk.vadd(hub, mk.vadd(mk.vadd(mk.vmul(x, a), mk.vmul(u, b)), mk.vmul(w, c)))
    parts = [mk.tube(top, hub, 0.024, 14, "Mat_Steel_Dark"), mk.tube(mk.vadd(hub, mk.vmul(w, -0.010)), mk.vadd(hub, mk.vmul(w, 0.008)), 0.034, 24, "Mat_Alu"),
             mk.tube(mk.vadd(hub, mk.vmul(w, 0.008)), mk.vadd(hub, mk.vmul(w, 0.013)), 0.024, 20, "Mat_Steel_Dark")]
    for k in range(6):
        a = math.pi / 3 * k
        q = p(0.025 * math.cos(a), 0.025 * math.sin(a), 0.008)
        parts.append(mk.tube(q, mk.vadd(q, mk.vmul(w, 0.004)), 0.0034, 6, "Mat_Steel"))
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            parts.append(mk.obox(p(sx * 0.020, sz * 0.014), p(sx * 0.158, sz * 0.082), 0.022, 0.009, "Mat_Alu", up=w))
        grip = _smooth([p(sx * 0.148, 0.100), p(sx * 0.166, 0.070), p(sx * 0.176, 0.0), p(sx * 0.166, -0.070), p(sx * 0.148, -0.100)], 6)
        parts.append(mk.polytube([tuple(q) for q in grip], 0.0150, 12, "Mat_Wood"))
        parts += [mk.sphere(p(sx * 0.147, sz * 0.101), 0.0150, 12, 8, "Mat_Wood") for sz in (-1.0, 1.0)]
    m = merge(parts)
    m.smooth_angle = 45.0
    G.pivot("Ctl_Yoke_Wheel", "Ctl_Yoke", top, m, hinge_axes=(x, mk.vcross(w, x), w), lod=False, extras=G.control("Y", -80.0, 80.0, "yoke_wheel", "wheel_top_left"))
    G.point("Pt_Hand_L", p(-0.17, 0.0), parent="Cockpit")

    q = (0.0, -2.30, FLOOR + 0.12)
    ped = [mk.tube((0.0, q[1], q[2] - 0.10), (0.0, q[1], q[2] + 0.03), 0.020, 12, "Mat_Steel_Dark")]
    for k in (-1.0, 1.0):
        c = (k * 0.155, q[1], q[2])
        ped.append(mk.obox(q, c, 0.030, 0.016, "Mat_Interior"))
        ped.append(mk.obox(mk.vadd(c, (0, 0.0, -0.07)), mk.vadd(c, (0, 0.045, 0.13)), 0.100, 0.012, "Mat_Interior", up=(0, 1, 0)))
        ped += [mk.tube(mk.vadd(c, (-0.045, -0.012 + 0.0105 * i, -0.055 + 0.040 * i)), mk.vadd(c, (0.045, -0.012 + 0.0105 * i, -0.055 + 0.040 * i)), 0.005, 6, "Mat_Steel") for i in range(5)]
        ped.append(mk.torus(mk.vadd(c, (0, 0.0, 0.045)), (0, 1, 0.2), 0.050, 0.005, 20, 6, "Mat_Leather"))
    G.pivot("Ctl_Rudder_Pedals", "Cockpit", q, merge(ped), lod=False, extras=G.control("Y", -15.0, 15.0, "pedals", "right_foot_forward"))


def _lever(name, o, ln, lean, knob, lo, hi, kind, positive, r=0.0135, side=0.0, **more):
    a = math.radians(lean)
    tip = (o[0] + side, o[1] + ln * math.sin(a), o[2] + ln * math.cos(a))
    m = merge([mk.obox(o, tip, 0.0045, 0.010, "Mat_Steel", up=(0, 1, 0)), mk.sphere(tip, r, 14, 10, knob, (0.9, 0.9, 1.5) if r > 0.015 else (1, 1, 1))])
    m.smooth_angle = 40.0
    G.pivot(name, "Cockpit", o, m, lod=False, extras=G.control("X", lo, hi, kind, positive, **more))
    return tip


def _levers():
    """Throttles and mixture on the left wall, propellers and hydraulics on the pedestal [photo; single places assumed]."""
    y, z = -2.74, 0.10
    quad = [mk.plate([(-0.12, -0.10), (0.12, -0.10), (0.13, 0.05), (0.07, 0.105), (-0.07, 0.105), (-0.13, 0.05)], 0.012, "Mat_Interior", origin=(-0.462, y, z), u=(0, 1, 0), v=(0, 0, 1)),
            mk.plate([(-0.12, -0.10), (0.12, -0.10), (0.13, 0.05), (0.07, 0.105), (-0.07, 0.105), (-0.13, 0.05)], 0.008, "Mat_Interior", origin=(-0.368, y, z), u=(0, 1, 0), v=(0, 0, 1)),
            mk.tube((-0.462, y, z), (-0.365, y, z), 0.012, 12, "Mat_Steel"), mk.box((-0.415, y, z - 0.08), (0.09, 0.22, 0.02), "Mat_Interior"),
            mk.obox((-0.415, y + 0.08, z - 0.09), (-0.415, y + 0.05, FLOOR), 0.03, 0.03, "Mat_Interior", up=(0, 1, 0)), mk.obox((-0.415, y - 0.08, z - 0.09), (-0.415, y - 0.05, FLOOR), 0.03, 0.03, "Mat_Interior", up=(0, 1, 0))]
    inside_static("Throttle_Quadrant", merge(quad), True)
    # a captured aircraft was reported to have throttles that open the wrong way for its testers: pulled back
    for i, x in ((1, -0.436), (2, -0.412)):
        _lever(f"Ctl_Throttle_{i}", (x, y, z), 0.245, 24.0, "Mat_Bakelite", 0.0, 44.0, "throttle", "lever_aft_opens", 0.019, 0.012)
    for i, x in ((1, -0.392), (2, -0.378)):
        _lever(f"Ctl_Mixture_{i}", (x, y, z), 0.175, 28.0, "Mat_Lamp_Red", 0.0, 40.0, "mixture", "lever_aft_cuts_off", 0.012)

    ped = [mk.plate([(-2.52, FLOOR), (-2.36, FLOOR), (-2.36, 0.20), (-2.44, 0.245), (-2.52, 0.22), (-2.545, 0.14)], 0.10, "Mat_Interior", origin=(-0.115, 0, 0), u=(0, 1, 0), v=(0, 0, 1)),
           mk.plate([(-2.52, FLOOR), (-2.36, FLOOR), (-2.36, 0.12), (-2.44, 0.165), (-2.52, 0.14), (-2.545, 0.06)], 0.10, "Mat_Interior", origin=(0.115, 0, 0), u=(0, 1, 0), v=(0, 0, 1))]
    inside_static("Pedestal", merge(ped), True)
    for i, x in ((1, -0.133), (2, -0.108)):
        _lever(f"Ctl_Prop_{i}", (x, -2.455, 0.20), 0.150, -12.0, "Mat_Black", 0.0, 34.0, "propeller_pitch", "lever_aft_coarse", 0.0150, positions=["fine", "coarse"])
    _lever("Ctl_Gear", (0.095, -2.455, 0.12), 0.165, -14.0, "Mat_Lamp_Red", 0.0, 40.0, "landing_gear", "lever_aft_retracts", 0.0145)
    _lever("Ctl_Flaps", (0.130, -2.455, 0.12), 0.150, -14.0, "Mat_Black", 0.0, 48.0, "flaps", "lever_aft_lowers", 0.0135, detents=[0.0, 25.0, 45.0, 60.0])
    c = (-0.300, -2.975, -0.165)  # trim wheels beside the seat, brake lever on the column [assumed]
    wheel = merge([mk.torus(c, (1, 0, 0), 0.085, 0.009, 30, 8, "Mat_Black"), mk.tube(mk.vadd(c, (-0.020, 0, 0)), mk.vadd(c, (0.020, 0, 0)), 0.016, 12, "Mat_Steel")]
                  + [mk.obox(c, mk.vadd(c, (0, 0.085 * math.cos(a), 0.085 * math.sin(a))), 0.008, 0.012, "Mat_Steel_Dark", up=(1, 0, 0)) for a in (0.4, 2.5, 4.6)])
    G.pivot("Ctl_Trim_Elevator", "Cockpit", c, wheel, lod=False, extras=G.control("X", -720.0, 720.0, "trim_elevator", "nose_down"))
    c = (-0.300, -2.78, FLOOR + 0.13)
    knob = merge([mk.tube(c, mk.vadd(c, (0, 0, 0.020)), 0.034, 20, "Mat_Black", 0.031), mk.box(mk.vadd(c, (0, 0.017, 0.0215)), (0.004, 0.028, 0.003), "Mat_Needle_White")])
    G.pivot("Ctl_Trim_Rudder", "Cockpit", c, knob, lod=False, hinge_axes=((0, 0, 1), (1, 0, 0), (0, 1, 0)), extras=G.control("X", -360.0, 360.0, "trim_rudder", "nose_left"))
    inside_static("Trim_Stand", merge([mk.box((-0.300, -2.78, FLOOR + 0.062), (0.09, 0.09, 0.124), "Mat_Interior"), mk.obox((-0.33, -2.975, FLOOR), (-0.33, -2.975, -0.145), 0.030, 0.014, "Mat_Interior", up=(1, 0, 0))]))
    o = (0.170, -2.575, 0.02)
    G.pivot("Ctl_Parking_Brake", "Cockpit", o, merge([mk.tube(o, mk.vadd(o, (0, -0.035, 0)), 0.005, 8, "Mat_Steel"), mk.box(mk.vadd(o, (0, -0.038, 0)), (0.050, 0.010, 0.016), "Mat_Lamp_Red")]),
            lod=False, extras=G.control("Z", 0.0, 0.04, "parking_brake", "pulled_out", "m"))
    G.point("Pt_Hand_R", (0.12, -2.50, 0.27), parent="Cockpit")


def _cushion(c, w, d, h, mat="Mat_Leather"):
    return mk.lens_plate([(a * w / 2, b * d / 2) for a, b in ((-1, -0.9), (-0.9, -1), (0.9, -1), (1, -0.9), (1, 0.9), (0.9, 1), (-0.9, 1), (-1, 0.9))], h, mat, origin=c, inset=0.03, steps=3)


def _seat():
    """Bucket for a seat parachute with a high back and belts [cutaway: item 11]."""
    s, z = SEAT_S, SEAT_Z
    parts = [mk.box((0, -s, z - 0.02), (0.44, 0.42, 0.016), "Mat_Seat"), _cushion((0.0, -s + 0.005, z + 0.045), 0.40, 0.38, 0.11)]
    back = [(-0.22, 0.0), (0.22, 0.0), (0.22, 0.44), (0.17, 0.60), (0.09, 0.66), (-0.09, 0.66), (-0.17, 0.60), (-0.22, 0.44)]
    lean = mk.vnorm((0.0, -0.16, 0.985))
    bo = (0.0, -s - 0.205, z)
    parts.append(mk.plate(back, 0.010, "Mat_Seat", origin=bo, u=(1, 0, 0), v=lean))
    parts.append(mk.plate([(a * 0.86, 0.10 + b * 0.72) for a, b in back], 0.040, "Mat_Leather", origin=mk.vadd(bo, (0, 0.024, 0)), u=(1, 0, 0), v=lean))
    for k in (-1.0, 1.0):
        parts.append(mk.plate([(-0.20, -0.02), (0.20, -0.02), (0.19, 0.12), (-0.08, 0.19), (-0.20, 0.30)], 0.008, "Mat_Seat", origin=(k * 0.220, -s, z), u=(0, 1, 0), v=(0, 0, 1)))
        parts.append(mk.tube((k * 0.17, -s - 0.17, FLOOR), (k * 0.17, -s - 0.20, z + 0.30), 0.016, 10, "Mat_Steel_Dark"))
        parts.append(mk.tube((k * 0.17, -s + 0.17, FLOOR), (k * 0.17, -s + 0.15, z - 0.02), 0.014, 8, "Mat_Steel_Dark"))
        parts.append(mk.obox((k * 0.075, -s - 0.247, z + 0.55), (k * 0.070, -s - 0.150, z + 0.10), 0.042, 0.004, "Mat_Webbing", up=(0, 1, 0)))
    parts.append(mk.obox((-0.20, -s + 0.02, z + 0.105), (0.20, -s + 0.02, z + 0.105), 0.045, 0.004, "Mat_Webbing"))
    m = merge(parts)
    m.smooth_angle = 35.0
    inside_static("Seat_Pilot", m, True)


def _surroundings():
    """Walls of the station: pipes, oxygen and map case, control rods under the floor's edge [assumed]."""
    parts = []
    wall = lambda s, z: B.fus_x_at(s, z)
    for sx in (-1.0, 1.0):
        for i, z in enumerate((-0.10, -0.06, -0.02)):
            pts = [(sx * (wall(s, z) - 0.028), -s, z) for s in G.stations(2.15, 3.50, 0.27)]
            parts.append(mk.polytube(pts, 0.006 if i else 0.010, 6, "Mat_Alu" if i else "Mat_Steel_Dark"))
    x = wall(3.0, 0.22) - 0.045
    parts.append(mk.box((x, -3.0, 0.20), (0.030, 0.28, 0.20), "Mat_Canvas"))
    parts.append(mk.box((x - 0.018, -3.0, 0.24), (0.004, 0.24, 0.20), "Mat_Paper"))
    parts.append(mk.tube((wall(3.30, -0.12) - 0.085, -3.24, -0.12), (wall(3.30, -0.12) - 0.085, -3.48, -0.12), 0.055, 16, "Mat_Oxygen"))
    parts += [mk.box((-wall(3.2, 0.30) + 0.050, -3.15, 0.30), (0.030, 0.16, 0.10), "Mat_Black")]
    parts += [mk.tube((-wall(3.2, 0.30) + 0.066, -3.10 - 0.05 * i, 0.30), (-wall(3.2, 0.30) + 0.078, -3.10 - 0.05 * i, 0.30), 0.012, 12, "Mat_Alu") for i in range(3)]
    inside_static("Pilot_Side_Equipment", merge(parts), True)


def build_cockpit():
    del SCREWS[:]
    G.MUST["eye_pilot"] = EYE
    w = min(B.fus_x_at(s, FLOOR - 0.01) for s in (2.05, 2.6, 3.0, 3.5)) - 0.02
    inside_static("Floor_Cockpit", mk.box((0.0, -(2.05 + 3.52) / 2, FLOOR - 0.006), (2 * w, 3.52 - 2.05, 0.010), "Mat_Floor"))
    _panel()
    _yoke()
    _levers()
    _seat()
    _surroundings()
