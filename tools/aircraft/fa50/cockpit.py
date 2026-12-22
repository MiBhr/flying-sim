"""Tandem cockpit of the FA-50GF: two stepped stations, side stick on the right console, throttle on
the left one, two large multi-function displays with a pedestal between them, wide-angle head-up
display in front, repeater panel behind.

Sources: cockpit photographs IMG_4509, IMG_4510, IMG_4573 (README "References"), side view (seats,
coamings, head-up display). Arrangement and proportions follow the photographs; the content of the
displays, the switch panels' legends and the standby dial scales are typical, not copied from a
manual (README "Plan coverage"). Same frame as geom.py.
"""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import merge

P = G.P

# dial scales: (value, clock angle in degrees clockwise from 12 o'clock)
SCALES = {
    "asi": ([(0.0, 0.0), (800.0, 330.0)], "airspeed_kt", "kt"),
    "alt": ([(0.0, 0.0), (10.0, 360.0)], "altitude_kft", "kft"),
}

INSIDE = []  # mesh nodes that build.py checks against the fuselage skin

# station-wise description of the two crew places: panel face, floor, console top, seat
FRONT = dict(tag="Front", panel_s=3.02, panel_z=(-0.33, 0.235), hw=0.355, floor=-0.565, console=-0.085,
             console_s=(3.10, 4.22), seat_s=3.95, seat_z=-0.24, eye=G.EYE_FRONT, pedals_s=2.66, coaming_s=(2.62, 3.05))
REAR = dict(tag="Rear", panel_s=4.70, panel_z=(-0.17, 0.42), hw=0.350, floor=-0.40, console=0.075,
            console_s=(4.78, 5.78), seat_s=5.62, seat_z=-0.06, eye=G.EYE_REAR, pedals_s=4.40, coaming_s=(4.28, 4.74))
CON_X = 0.225  # inner edge of the consoles


def inside_static(name, mesh, parent="Cockpit", **kw):
    G.static(name, parent, mesh, **kw)
    INSIDE.append(name)
    return name


def wall_x(s, z):
    """Inner wall: 3 cm inside the skin, and never wider than the sill above it."""
    return min(G.body_x(s, min(z, G.pchip(s, G.ZT_F) - 0.03)) - 0.030, G.pchip(s, G.SILL_X) - 0.012)


def quad_uv(a, b, c, d, mat, key):
    u0, v0, u1, v1 = G.MUST["uv_dials"][key]
    return mk.quad(a, b, c, d, mat, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))


UNIT = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))


def build_tub():
    """Side walls, consoles, floors and bulkheads."""
    m = mk.Mesh("Mat_Cockpit_Grey")
    for st in (FRONT, REAR):
        s0 = 2.60 if st is FRONT else 4.34
        s1 = 4.34 if st is FRONT else 5.84
        ss = G.stations(s0, s1, 0.10)
        for sx in (1.0, -1.0):
            rows = []
            for s in ss:
                zt = G.pchip(s, G.ZT_F) - 0.002
                if s < 2.95:
                    zt = min(zt, G.pchip(s, G.ZT_F) - 0.035)
                zc = st["console"]
                xw = max(wall_x(s, zt), CON_X + 0.02)
                rows.append([(sx * xw, -s, zt), (sx * xw, -s, zc), (sx * CON_X, -s, zc), (sx * CON_X, -s, st["floor"])])
            for r0, r1 in zip(rows, rows[1:]):
                for k in range(3):
                    f = (r0[k], r1[k], r1[k + 1], r0[k + 1])
                    m.add(mk.quad(*(f if sx < 0 else reversed(f)), "Mat_Cockpit_Grey"))
        m.add(mk.quad((-CON_X, -s1, st["floor"]), (CON_X, -s1, st["floor"]), (CON_X, -s0, st["floor"]), (-CON_X, -s0, st["floor"]),
                      "Mat_Floor"))
    for s, z0, z1, hw in ((2.60, FRONT["floor"], 0.05, 0.29), (4.34, FRONT["floor"], 0.24, 0.44), (5.84, REAR["floor"], 0.52, 0.36)):
        m.add(mk.box(P(0, s, (z0 + z1) / 2), (2 * hw, 0.02, z1 - z0), "Mat_Cockpit_Grey"))
    m.smooth_angle = 25.0
    inside_static("Cockpit_Tub", m, keep_normals=True)


def _bezel(cx, y, cz, w, h, key, d=0.022):
    """Display with its bezel and the push-buttons round it, facing aft."""
    out = [mk.box((cx, y + 0.02, cz), (w + 0.045, 0.05, h + 0.045), "Mat_Panel_Black"),
           quad_uv((cx - w / 2, y - 0.0065, cz - h / 2), (cx + w / 2, y - 0.0065, cz - h / 2),
                   (cx + w / 2, y - 0.0065, cz + h / 2), (cx - w / 2, y - 0.0065, cz + h / 2), "Mat_Displays", key)]
    n = 5
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        for sg in (-1, 1):
            out.append(mk.box((cx + t * w, y - 0.008, cz + sg * (h / 2 + 0.012)), (0.013, 0.008, 0.010), "Mat_Steel_Dark"))
            out.append(mk.box((cx + sg * (w / 2 + 0.012), y - 0.008, cz + t * h), (0.010, 0.008, 0.013), "Mat_Steel_Dark"))
    return merge(out)


def _screen(name, cx, y, cz, w, h):
    """Live page: a quad with its own material and UV 0..1, drawn by the application."""
    m = mk.quad((cx - w / 2, y, cz - h / 2), (cx + w / 2, y, cz - h / 2), (cx + w / 2, y, cz + h / 2), (cx - w / 2, y, cz + h / 2),
                "Mat_Screen", UNIT)
    G.node(name, "Cockpit", "mesh", origin=(cx, y, cz), mesh=m, keep_normals=True, lod=False)


def _gauge(name, key, cx, y, cz, r):
    uv = G.MUST["uv_dials"][key]
    body = merge([mk.tube((cx, y + 0.03, cz), (cx, y - 0.004, cz), r * 1.10, 24, "Mat_Panel_Black"),
                  mk.disc((cx, y - 0.0055, cz), (0, -1, 0), r, 28, "Mat_Displays", uv)])
    G.node(name, "Cockpit", "mesh", origin=(cx, y, cz), mesh=body, keep_normals=True, lod=False)
    if key not in SCALES:
        return
    scale, quantity, unit = SCALES[key]
    (v0, c0), (v1, c1) = scale[0], scale[-1]
    pts = [{"value": round(v0 + (v1 - v0) * k / 8, 6), "angle_deg": round(-(c1 - c0) * k / 8, 6) + 0.0} for k in range(9)]
    o = (cx, y - 0.009, cz)
    w = r * 0.06
    nd = mk.Mesh("Mat_White")
    nd.v = [(cx + w, o[1], cz - r * 0.2), (cx - w, o[1], cz - r * 0.2), (cx - w * 0.3, o[1], cz + r * 0.84),
            (cx + w * 0.3, o[1], cz + r * 0.84)]
    nd.face((0, 3, 2, 1))
    G.node(name + "_Needle", name, origin=o, extras={"instrument": {
        "quantity": quantity, "unit": unit, "axis": "Z", "wraps": key == "alt", "scale": pts}})
    G.node(name + "_Needle_Mesh", name + "_Needle", "mesh", origin=o, mesh=nd, keep_normals=True, lod=False)


def build_panel(st):
    tag, s = st["tag"], st["panel_s"]
    y = -s
    z0, z1 = st["panel_z"]
    hw = st["hw"]
    zs = z1 - 0.115  # centre of the big displays
    side = 0.205  # 8-inch class display, square [photograph: just under a third of the panel width each]
    face = [mk.box((0, y + 0.045, (z0 + z1) / 2), (2 * CON_X + 0.02, 0.06, z1 - z0), "Mat_Cockpit_Grey"),
            mk.box((0, y + 0.045, (z1 + st["console"]) / 2 + 0.01), (2 * hw, 0.06, z1 - st["console"] - 0.02), "Mat_Cockpit_Grey")]
    # knee panels under the displays
    face.append(mk.box((0, y - 0.005, z0 + 0.10), (0.17, 0.05, 0.20), "Mat_Cockpit_Grey"))
    for sx in (-1, 1):
        for k in range(4):
            face.append(mk.box((sx * (0.24 + 0.028 * k), y + 0.012, zs - 0.145), (0.016, 0.012, 0.022), "Mat_Steel_Dark"))
    inside_static(f"Instrument_Panel_{tag}", merge(face), lod=True)
    dx = 0.222
    for sx, key, nm in ((-1, "mfd_flight", "L"), (1, "mfd_engine", "R")):
        G.node(f"MFD_{tag}_{nm}", "Cockpit", "mesh", origin=(sx * dx, y, zs), mesh=_bezel(sx * dx, y + 0.008, zs, side, side, key),
               keep_normals=True, lod=False)
        _screen(f"Display_{tag}_MFD_{nm}", sx * dx, y - 0.0005, zs, side, side)
    # centre: up-front controls with their display, standby instruments, caution lights below
    ped = [mk.box((0, y + 0.016, zs + 0.035), (0.170, 0.07, 0.150), "Mat_Panel_Black"),
           quad_uv((-0.080, y - 0.0205, zs - 0.036), (0.080, y - 0.0205, zs - 0.036), (0.080, y - 0.0205, zs + 0.106),
                   (-0.080, y - 0.0205, zs + 0.106), "Mat_Displays", "icp"),
           quad_uv((-0.075, y - 0.031, z0 + 0.03), (0.075, y - 0.031, z0 + 0.03), (0.075, y - 0.031, z0 + 0.17),
                   (-0.075, y - 0.031, z0 + 0.17), "Mat_Displays", "caution")]
    G.node(f"Upfront_Controls_{tag}", "Cockpit", "mesh", origin=(0, y, zs), mesh=merge(ped), keep_normals=True, lod=False)
    _gauge(f"Instr_Horizon_{tag}", "horizon", 0.0, y - 0.012, zs - 0.095, 0.040)
    _gauge(f"Instr_ASI_{tag}", "asi", -0.062, y - 0.012, zs - 0.158, 0.030)
    _gauge(f"Instr_Altimeter_{tag}", "alt", 0.062, y - 0.012, zs - 0.158, 0.030)
    # coaming over the panel
    a, b = st["coaming_s"]
    rows = []
    for k in range(6):
        t = k / 5
        ss = a + (b - a) * t
        top = min(z1 + 0.055 - 0.05 * (1 - t), (G.pchip(ss, G.CAN_TOP) - 0.10))
        w = min(hw + 0.02, wall_x(ss, G.pchip(ss, G.ZT_F)) if ss < 2.95 else G.pchip(ss, G.SILL_X) - 0.035)
        rows.append([(w * math.cos(math.pi * i / 10), -ss, z1 - 0.02 + (top - z1 + 0.02) * max(math.sin(math.pi * i / 10), 0.0) ** 0.6)
                     for i in range(11)])
    c = mk.loft(rows, "Mat_Panel_Black", closed=False)
    for i in range(len(c.f)):
        if G.face_normal(c, i)[2] < 0:
            c.f[i] = tuple(reversed(c.f[i]))
    c.add(mk.box((0, -b + 0.01, z1 + 0.003), (2 * hw * 0.92, 0.018, 0.045), "Mat_Panel_Black"))
    c.smooth_angle = 45.0
    G.static(f"Coaming_{tag}", "Cockpit", c, keep_normals=True)


def build_hud():
    """Wide-angle head-up display: housing in the coaming, two posts, the combiner glass."""
    z = FRONT["panel_z"][1]
    body = merge([mk.box(P(0, 2.95, z + 0.045), (0.19, 0.30, 0.09), "Mat_Panel_Black"),
                  mk.disc(P(0, 2.97, z + 0.0915), (0, 0, 1), 0.062, 28, "Mat_Glass_Hud", up=(0, 1, 0)),
                  mk.obox(P(-0.098, 3.08, z + 0.06), P(-0.098, 2.985, z + 0.245), 0.012, 0.03, "Mat_Panel_Black"),
                  mk.obox(P(0.098, 3.08, z + 0.06), P(0.098, 2.985, z + 0.245), 0.012, 0.03, "Mat_Panel_Black"),
                  # video camera behind the combiner
                  mk.box(P(0, 2.80, z + 0.095), (0.05, 0.07, 0.04), "Mat_Panel_Black")])
    G.static("HUD_Unit", "Cockpit", body)
    a, b = (3.075, z + 0.090), (2.985, z + 0.247)
    q = [P(-0.092, *a), P(0.092, *a), P(0.092, *b), P(-0.092, *b)]
    c = P(0.0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    G.node("HUD_Combiner", "Cockpit", "mesh", origin=c, mesh=mk.quad(*q, "Mat_Glass_Hud", UNIT), keep_normals=True, lod=False)
    n = 0.0015
    q2 = [mk.vadd(p, (0.0, -n, 0.0)) for p in q]
    G.node("Display_HUD", "Cockpit", "mesh", origin=c, mesh=mk.quad(*q2, "Mat_Hud_Symbols", UNIT), keep_normals=True,
           lod=False)


def build_seat(st):
    """Ejection seat: rails, bucket, back cushion, parachute box with canopy breakers, side guards,
    yellow-and-black firing handle between the knees [photographs]."""
    s, z, tag = st["seat_s"], st["seat_z"], st["tag"]
    lean = 0.27  # rails follow the drawn seats, about 15 deg aft
    top = G.HEADBOX_TOP[0 if st is FRONT else 1]

    def at(dz, ds=0.0):  # point on the back line, dz above the seat pan
        return s + ds + lean * dz

    h = top - z
    out = []
    for sx in (-1, 1):
        out.append(mk.obox(P(sx * 0.15, at(-0.12, 0.13), z - 0.12), P(sx * 0.15, at(h, 0.06), top), 0.035, 0.05, "Mat_Steel_Dark", up=(0, 1, 0)))
        out.append(mk.obox(P(sx * 0.215, s - 0.20, z + 0.01), P(sx * 0.215, s + 0.06, z + 0.03), 0.025, 0.20, "Mat_Panel_Black"))
        out.append(mk.sphere(P(sx * 0.12, at(h * 0.86, -0.09), z + h * 0.86), 0.05, 12, 8, "Mat_Panel_Black", scale=(0.45, 1.2, 1.9)))
    out.append(mk.box(P(0, s - 0.17, z - 0.04), (0.42, 0.44, 0.10), "Mat_Panel_Black"))
    out.append(mk.box(P(0, s - 0.16, z + 0.035), (0.36, 0.42, 0.06), "Mat_Cushion"))
    out.append(mk.obox(P(0, at(0.05, -0.02), z + 0.05), P(0, at(h * 0.62, -0.02), z + h * 0.62), 0.36, 0.09, "Mat_Cushion", up=(0, 1, 0)))
    out.append(mk.obox(P(0, at(h * 0.62, 0.0), z + h * 0.62), P(0, at(h, 0.0), top), 0.30, 0.17, "Mat_Panel_Black", up=(0, 1, 0)))
    out.append(mk.obox(P(0, at(h * 0.70, -0.10), z + h * 0.70), P(0, at(h * 0.93, -0.10), z + h * 0.93), 0.21, 0.05, "Mat_Cushion", up=(0, 1, 0)))
    for sx in (-1, 1):  # harness and lap belts
        out.append(mk.obox(P(sx * 0.075, at(h * 0.66, -0.10), z + h * 0.66), P(sx * 0.055, at(0.12, -0.08), z + 0.12), 0.045, 0.008, "Mat_Strap", up=(0, 1, 0)))
        out.append(mk.obox(P(sx * 0.19, s - 0.02, z + 0.08), P(sx * 0.04, s - 0.10, z + 0.10), 0.045, 0.008, "Mat_Strap"))
    u = G.MUST["uv_dials"]["handle"]
    loop = mk.torus(P(0, s - 0.40, z + 0.055), (0, 1, 0), 0.045, 0.012, 20, 8, "Mat_Displays")
    loop.fuv = [tuple((u[0] + (u[2] - u[0]) * (0.2 + 0.6 * ((i + k) % 5) / 5), u[1] + (u[3] - u[1]) * (0.2 + 0.6 * (k % 2)))
                      for k in range(len(f))) for i, f in enumerate(loop.f)]
    out.append(loop)
    m = merge(out)
    m.smooth_angle = 35.0
    G.static(f"Seat_{tag}", "Cockpit", m)


def build_controls(st):
    tag = st["tag"]
    front = st is FRONT
    suf = "" if front else "_Rear"
    zc = st["console"]
    s0, s1 = st["console_s"]
    # switch panels on both consoles
    pan = []
    for sx in (-1, 1):
        w = 0.105
        for k, (a, b) in enumerate(((0.62, 0.80), (0.80, 0.98))):
            sa, sb = s0 + (s1 - s0) * a, s0 + (s1 - s0) * b
            xa, xb = sorted((sx * (CON_X + 0.012), sx * (CON_X + 0.012 + w)))
            u0, v0, u1, v1 = G.MUST["uv_dials"]["console"]
            du = (u1 - u0) / 4
            i = k + (0 if sx < 0 else 2)
            pan.append(mk.quad(P(xa, sb, zc + 0.004), P(xb, sb, zc + 0.004), P(xb, sa, zc + 0.004), P(xa, sa, zc + 0.004), "Mat_Displays",
                               ((u0 + du * i, v0), (u0 + du * (i + 1), v0), (u0 + du * (i + 1), v1), (u0 + du * i, v1))))
    G.static(f"Console_Panels_{tag}", "Cockpit", merge(pan), keep_normals=True, lod=False)

    # side stick, right console: a force stick that moves only a few millimetres
    sx, ss = 0.300, s0 + 0.36
    o = P(sx, ss, zc + 0.02)
    grip = merge([mk.lathe([(0.030, 0.0), (0.022, 0.03), (0.017, 0.05), (0.019, 0.09), (0.023, 0.13), (0.021, 0.165), (0.024, 0.185),
                            (0.020, 0.205), (1e-4, 0.212)], o, (0, 0.10, 1), 16, "Mat_Panel_Black", hint=(1, 0, 0)),
                  mk.box(mk.vadd(o, (0.0, 0.040, 0.165)), (0.012, 0.018, 0.022), "Mat_Lamp_Red"),
                  mk.box(mk.vadd(o, (-0.012, -0.004, 0.205)), (0.010, 0.010, 0.012), "Mat_White"),
                  mk.tube(mk.vadd(o, (0, 0, -0.02)), mk.vadd(o, (0, 0, 0.012)), 0.040, 20, "Mat_Steel_Dark")])
    G.pivot("Ctl_Stick" + suf, "Cockpit", o, grip, lod=False, extras={"control": {
        "axes": [{"axis": "X", "unit": "deg", "min": -4.0, "max": 4.0, "rest": 0.0, "positive": "stick_aft"},
                 {"axis": "Z", "unit": "deg", "min": -4.0, "max": 4.0, "rest": 0.0, "positive": "stick_left"}]}})
    # throttle, left console
    tx, ts = -0.300, s0 + 0.42
    to = P(tx, ts, zc - 0.06)
    th = merge([mk.obox(to, mk.vadd(to, (0, 0, 0.135)), 0.022, 0.040, "Mat_Steel_Dark", up=(0, 1, 0)),
                mk.sphere(mk.vadd(to, (0.012, 0, 0.165)), 0.040, 16, 10, "Mat_Panel_Black", scale=(1.15, 1.35, 0.85)),
                mk.box(mk.vadd(to, (0.050, 0.012, 0.165)), (0.010, 0.030, 0.018), "Mat_Steel_Dark"),
                mk.box(mk.vadd(to, (0.030, -0.030, 0.198)), (0.012, 0.012, 0.010), "Mat_White")])
    G.pivot("Ctl_Throttle" + suf, "Cockpit", to, th, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -50.0, "max": 0.0, "rest": 0.0, "detents": [-50.0, -8.0, 0.0],
        "positive": "lever_aft_closes"}})
    slot = mk.box(P(tx, ts, zc + 0.003), (0.035, 0.26, 0.006), "Mat_Panel_Black")
    G.static("Throttle_Slot" + suf, "Cockpit", slot, lod=False)
    # rudder pedals
    ps, pz = st["pedals_s"], st["floor"] + 0.14
    pd = []
    for q in (-1, 1):
        pd.append(mk.obox(P(q * 0.115, ps + 0.02, pz - 0.055), P(q * 0.115, ps - 0.035, pz + 0.075), 0.095, 0.018, "Mat_Steel_Dark", up=(0, 1, 0)))
        pd.append(mk.tube(P(q * 0.115, ps - 0.02, pz), P(q * 0.115, ps - 0.10, pz + 0.06), 0.012, 8, "Mat_Steel"))
    G.pivot("Ctl_Rudder_Pedals" + suf, "Cockpit", P(0, ps, pz), merge(pd), lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -12.0, "max": 12.0, "rest": 0.0, "positive": "right_pedal_forward"}})
    # undercarriage lever, left of the left display
    go = P(-0.315, st["panel_s"] - 0.02, st["panel_z"][1] - 0.27)
    gl = merge([mk.obox(go, mk.vadd(go, (0, -0.055, -0.012)), 0.012, 0.012, "Mat_Steel"),
                mk.tube(mk.vadd(go, (-0.010, -0.066, -0.014)), mk.vadd(go, (0.010, -0.066, -0.014)), 0.019, 18, "Mat_Lamp_Red")])
    G.pivot("Ctl_Gear" + suf, "Cockpit", go, gl, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -50.0, "max": 0.0, "rest": 0.0, "detents": [-50.0, 0.0], "positive": "lever_down_extends"}})
    if front:
        G.point("Pt_Hand_L", mk.vadd(to, (0.012, 0, 0.165)), parent="Cockpit")
        G.point("Pt_Hand_R", mk.vadd(o, (0, 0.01, 0.15)), parent="Cockpit")


def build_cockpit():
    build_tub()
    build_hud()
    for st in (FRONT, REAR):
        build_panel(st)
        build_seat(st)
        build_controls(st)
    # transparent blast shield with its frame between the two places [side view]
    G.static("Rear_Coaming_Hoop", "Cockpit", merge([
        mk.tube(P(sx * 0.12, 4.30, 0.42), P(sx * 0.10, 4.44, 0.62), 0.010, 8, "Mat_Panel_Black") for sx in (-1, 1)]
        + [mk.box(P(0, 4.45, 0.63), (0.22, 0.05, 0.03), "Mat_Panel_Black")]))
