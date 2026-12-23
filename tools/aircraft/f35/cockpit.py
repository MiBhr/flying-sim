"""Single-seat cockpit of the F-35A: one panoramic display under a deep coaming, side stick on the
right console, throttle on the left one, a pedestal with the standby display, no head-up display.

Sources: simulator and mock-up photographs `cockpit_sim`, `cockpit_mockup` (README "Numbers and
sources"). Arrangement and proportions follow the photographs; display content and switch legends are
typical, not copied from a manual (README "Plan coverage"). Same frame as geom.py.
"""

import math

import geom as G
from lib import meshkit as mk
from lib.meshkit import merge

P = G.P
INSIDE = []  # mesh nodes that build.py checks against the fuselage skin

S_FRONT, S_BACK = 2.32, 4.46
FLOOR, CONSOLE = 0.035, 0.400
CON_X = 0.235  # inner edge of the consoles
CONSOLE_S = (2.78, 3.86)
PANEL_S = 2.735
DISP_W, DISP_H, DISP_Z = 0.508, 0.203, 0.655  # 20 x 8 in [web]
TILT = math.radians(12)  # the display leans forward at its top edge
SEAT_S, SEAT_Z, SEAT_TOP = 3.56, 0.265, 1.205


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


def on_panel(x, z, out=0.0):
    """Point of the tilted panel face at height z; `out` metres towards the pilot."""
    dz = z - DISP_Z
    return (x, -PANEL_S + dz * math.tan(TILT) - out, z)


def panel_box(x, z, w, h, d, mat, out=0.0):
    """Box on the panel face: its front stands `out` towards the pilot."""
    a, b = on_panel(x, z - h / 2, out - d / 2), on_panel(x, z + h / 2, out - d / 2)
    return mk.obox(a, b, w, d, mat, up=(0, 1, 0))


def build_tub():
    """Side walls, consoles, floor and bulkheads."""
    m = mk.Mesh("Mat_Cockpit_Grey")
    for sx in (1.0, -1.0):
        rows = []
        for s in G.stations(S_FRONT, S_BACK, 0.10):
            zt = G.pchip(s, G.ZT_F) - 0.004
            zc = min(CONSOLE, zt - 0.02)
            xw = max(wall_x(s, zt), CON_X + 0.02)
            xm = max(min(G.body_x(s, zc) - 0.03, xw + 0.03), CON_X + 0.02)
            rows.append([(sx * xw, -s, zt), (sx * xm, -s, zc), (sx * CON_X, -s, zc), (sx * CON_X, -s, FLOOR)])
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(3):
                f = (r0[k], r1[k], r1[k + 1], r0[k + 1])
                m.add(mk.quad(*(f if sx < 0 else reversed(f)), "Mat_Cockpit_Grey"))
    m.add(mk.quad((-CON_X, -S_BACK, FLOOR), (CON_X, -S_BACK, FLOOR), (CON_X, -S_FRONT, FLOOR), (-CON_X, -S_FRONT, FLOOR), "Mat_Floor"))
    for s, z1, hw in ((S_FRONT, 0.52, 0.27), (S_BACK, 0.90, 0.32)):
        m.add(mk.box(P(0, s, (FLOOR + z1) / 2), (2 * hw, 0.02, z1 - FLOOR), "Mat_Cockpit_Grey"))
    # deck behind the seat, up to the end of the canopy
    for s0, s1 in ((S_BACK, 4.60), (4.60, 4.74), (4.74, 4.84)):
        w = [max(G.pchip(s, G.SILL_X) - 0.012, 0.05) for s in (s0, s1)]
        z = [G.pchip(s, G.ZT_F) - 0.012 for s in (s0, s1)]
        m.add(mk.quad((-w[0], -s0, z[0]), (w[0], -s0, z[0]), (w[1], -s1, z[1]), (-w[1], -s1, z[1]), "Mat_Panel_Black"))
    m.smooth_angle = 25.0
    inside_static("Cockpit_Tub", m, keep_normals=True)


def _screen(name, x, z, w, h, out, mat="Mat_Screen"):
    """Live page: a quad with its own material and UV 0..1, drawn by the application."""
    q = [on_panel(x + a * w / 2, z + b * h / 2, out) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    G.node(name, "Cockpit", "mesh", origin=on_panel(x, z, out), mesh=mk.quad(*q, mat, UNIT), keep_normals=True, lod=False)


def build_panel():
    # surround of the display, bezel with its narrow lower edge [simulator photograph]
    zc = DISP_Z
    face = [panel_box(0, zc, DISP_W + 0.050, DISP_H + 0.050, 0.05, "Mat_Panel_Black", 0.004),
            panel_box(0, zc - 0.155, 0.52, 0.07, 0.05, "Mat_Cockpit_Grey", 0.0)]
    for sx in (-1, 1):
        face.append(panel_box(sx * 0.300, zc - 0.075, 0.05, 0.20, 0.05, "Mat_Panel_Black", -0.004))
    inside_static("Instrument_Panel", merge(face))
    q = [on_panel(a * DISP_W / 2, zc + b * DISP_H / 2, 0.0055) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    G.node("Panorama_Unlit", "Cockpit", "mesh", origin=on_panel(0, zc), mesh=quad_uv(*q, "Mat_Displays", "panorama"), keep_normals=True, lod=False)
    _screen("Display_Panorama", 0, zc, DISP_W, DISP_H, 0.0075)
    # pedestal: keypad on the left, standby display on the right [mock-up and simulator photographs]
    pz = 0.375
    ped = [panel_box(0, pz, 0.225, 0.22, 0.10, "Mat_Panel_Black", 0.030)]
    k = [on_panel(a, pz + b, 0.0315) for a, b in ((-0.105, -0.075), (-0.010, -0.075), (-0.010, 0.085), (-0.105, 0.085))]
    ped.append(quad_uv(*k, "Mat_Displays", "keypad"))
    ped.append(mk.box(P(0, PANEL_S + 0.03, 0.15), (0.20, 0.16, 0.23), "Mat_Cockpit_Grey"))
    inside_static("Pedestal", merge(ped))
    k = [on_panel(a, pz + b, 0.0315) for a, b in ((0.004, -0.045), (0.106, -0.045), (0.106, 0.070), (0.004, 0.070))]
    G.node("Standby_Unlit", "Cockpit", "mesh", origin=on_panel(0.055, pz + 0.0125, 0.0315), mesh=quad_uv(*k, "Mat_Displays", "standby"),
           keep_normals=True, lod=False)
    _screen("Display_Standby", 0.055, pz + 0.0125, 0.102, 0.115, 0.0335)
    # coaming: a deep hood over the display, curved in plan [simulator photograph]
    rows = []
    for i in range(8):
        t = i / 7
        s = G.lerp(2.34, PANEL_S + 0.085, t)
        w = min(0.335, G.pchip(s, G.SILL_X) - 0.030)
        top = min(G.lerp(0.60, 0.815, t ** 0.7), G.pchip(s, G.CAN_TOP) - 0.12)
        base = G.lerp(0.52, 0.665, t)
        rows.append([(w * math.cos(math.pi * k / 14), -(s - 0.05 * abs(math.cos(math.pi * k / 14)) ** 3 * t),
                      base + (top - base) * max(math.sin(math.pi * k / 14), 0.0) ** 0.42) for k in range(15)])
    c = mk.loft(rows, "Mat_Panel_Black", closed=False)
    for i in range(len(c.f)):
        if G.face_normal(c, i)[2] < 0:
            c.f[i] = tuple(reversed(c.f[i]))
    lip = [rows[-1][k] for k in range(15)]
    c.add(mk.polytube(lip, 0.009, 8, "Mat_Panel_Black"))
    c.smooth_angle = 45.0
    G.static("Coaming", "Cockpit", c, keep_normals=True)


def build_helmet_display():
    """Plane on which the application draws the symbols of the helmet display. The aircraft has no
    head-up display and no such object; the plane stands in the pilot's line of sight."""
    ex, ey, ez = G.EYE
    d, w, h = 0.60, 0.44, 0.33
    y = ey + d
    q = [(-w / 2, y, ez - h / 2), (w / 2, y, ez - h / 2), (w / 2, y, ez + h / 2), (-w / 2, y, ez + h / 2)]
    G.node("Display_HMD", "Cockpit", "mesh", origin=(0.0, y, ez), mesh=mk.quad(*q, "Mat_Hmd_Symbols", UNIT), keep_normals=True, lod=False)


def build_seat():
    """Ejection seat: rails, bucket, cushions, head box with canopy breakers, side guards, yellow-and-black
    firing loop between the knees [photographs]."""
    s, z, top = SEAT_S, SEAT_Z, SEAT_TOP
    lean = 0.29
    h = top - z

    def at(dz, ds=0.0):  # point on the back line, dz above the seat pan
        return s + ds + lean * dz

    out = []
    up = (0, 1, 0)
    for sx in (-1, 1):
        out.append(mk.obox(P(sx * 0.16, at(-0.12, 0.13), z - 0.12), P(sx * 0.16, at(h, 0.08), top), 0.035, 0.06, "Mat_Steel_Dark", up=up))
        out.append(mk.obox(P(sx * 0.217, s - 0.22, z + 0.02), P(sx * 0.217, s + 0.06, z + 0.05), 0.026, 0.20, "Mat_Panel_Black"))
        out.append(mk.obox(P(sx * 0.105, at(h, 0.03), top - 0.02), P(sx * 0.105, at(h, 0.05), top + 0.055), 0.022, 0.05, "Mat_Steel_Dark", up=up))
        out.append(mk.obox(P(sx * 0.155, at(h * 0.72, -0.07), z + h * 0.72), P(sx * 0.155, at(h * 0.95, -0.07), z + h * 0.95), 0.035, 0.15, "Mat_Panel_Black", up=up))
    out.append(mk.box(P(0, s - 0.17, z - 0.05), (0.42, 0.44, 0.12), "Mat_Panel_Black"))
    out.append(mk.box(P(0, s - 0.16, z + 0.035), (0.37, 0.42, 0.07), "Mat_Cushion"))
    out.append(mk.obox(P(0, at(0.05, -0.02), z + 0.05), P(0, at(h * 0.66, -0.02), z + h * 0.66), 0.37, 0.10, "Mat_Cushion", up=up))
    out.append(mk.obox(P(0, at(h * 0.66, 0.02), z + h * 0.66), P(0, at(h, 0.02), top), 0.30, 0.20, "Mat_Panel_Black", up=up))
    out.append(mk.obox(P(0, at(h * 0.74, -0.09), z + h * 0.74), P(0, at(h * 0.95, -0.09), z + h * 0.95), 0.24, 0.06, "Mat_Cushion", up=up))
    for sx in (-1, 1):  # harness and lap belts
        out.append(mk.obox(P(sx * 0.08, at(h * 0.68, -0.10), z + h * 0.68), P(sx * 0.055, at(0.12, -0.09), z + 0.12), 0.045, 0.008, "Mat_Strap", up=up))
        out.append(mk.obox(P(sx * 0.19, s - 0.02, z + 0.09), P(sx * 0.04, s - 0.10, z + 0.11), 0.045, 0.008, "Mat_Strap"))
    u = G.MUST["uv_dials"]["handle"]
    loop = mk.torus(P(0, s - 0.40, z + 0.065), (0, 1, 0), 0.050, 0.012, 20, 8, "Mat_Displays")
    loop.fuv = [tuple((u[0] + (u[2] - u[0]) * (0.2 + 0.6 * ((i + k) % 5) / 5), u[1] + (u[3] - u[1]) * (0.2 + 0.6 * (k % 2)))
                      for k in range(len(f))) for i, f in enumerate(loop.f)]
    out.append(loop)
    m = merge(out)
    m.smooth_angle = 35.0
    G.static("Seat", "Cockpit", m)


def build_controls():
    zc = CONSOLE
    s0, s1 = CONSOLE_S
    pan = []
    for sx in (-1, 1):
        for k, (a, b) in enumerate(((0.00, 0.18), (0.58, 0.78), (0.80, 0.98))):
            sa, sb = s0 + (s1 - s0) * a, s0 + (s1 - s0) * b
            xa, xb = sorted((sx * (CON_X + 0.012), sx * (CON_X + 0.105)))
            u0, v0, u1, v1 = G.MUST["uv_dials"]["console"]
            du = (u1 - u0) / 6
            i = k + (0 if sx < 0 else 3)
            pan.append(mk.quad(P(xa, sb, zc + 0.004), P(xb, sb, zc + 0.004), P(xb, sa, zc + 0.004), P(xa, sa, zc + 0.004), "Mat_Displays",
                               ((u0 + du * i, v0), (u0 + du * (i + 1), v0), (u0 + du * (i + 1), v1), (u0 + du * i, v1))))
    G.static("Console_Panels", "Cockpit", merge(pan), keep_normals=True, lod=False)

    # side stick, right console: it moves only a few millimetres; forearm rest behind it
    sx, ss = 0.330, s0 + 0.38
    o = P(sx, ss, zc + 0.02)
    grip = merge([mk.lathe([(0.032, 0.0), (0.024, 0.03), (0.018, 0.05), (0.020, 0.09), (0.025, 0.13), (0.023, 0.165), (0.027, 0.190),
                            (0.022, 0.212), (1e-4, 0.219)], o, (0, 0.14, 1), 16, "Mat_Panel_Black", hint=(1, 0, 0)),
                  mk.box(mk.vadd(o, (0.0, 0.047, 0.165)), (0.012, 0.018, 0.022), "Mat_Lamp_Red"),
                  mk.box(mk.vadd(o, (-0.012, 0.004, 0.212)), (0.010, 0.010, 0.012), "Mat_White"),
                  mk.box(mk.vadd(o, (0.010, 0.010, 0.212)), (0.012, 0.012, 0.010), "Mat_Steel_Dark"),
                  mk.tube(mk.vadd(o, (0, 0, -0.02)), mk.vadd(o, (0, 0, 0.012)), 0.040, 20, "Mat_Steel_Dark")])
    G.pivot("Ctl_Stick", "Cockpit", o, grip, lod=False, extras={"control": {
        "axes": [{"axis": "X", "unit": "deg", "min": -4.0, "max": 4.0, "rest": 0.0, "positive": "stick_aft"},
                 {"axis": "Z", "unit": "deg", "min": -4.0, "max": 4.0, "rest": 0.0, "positive": "stick_left"}]}})
    G.static("Arm_Rest", "Cockpit", mk.box(P(sx + 0.01, ss + 0.24, zc + 0.055), (0.075, 0.24, 0.045), "Mat_Cushion"), lod=False)
    # throttle: a large grip that slides fore and aft on the left console
    tx, ts = -0.330, s0 + 0.40
    to = P(tx, ts, zc - 0.10)
    th = merge([mk.obox(mk.vadd(to, (0, 0, 0.05)), mk.vadd(to, (0, 0, 0.17)), 0.035, 0.060, "Mat_Steel_Dark", up=(0, 1, 0)),
                mk.sphere(mk.vadd(to, (0.0, 0, 0.215)), 0.050, 18, 10, "Mat_Panel_Black", scale=(0.95, 1.45, 0.95)),
                mk.sphere(mk.vadd(to, (0.0, 0.045, 0.235)), 0.034, 14, 8, "Mat_Panel_Black", scale=(1.0, 1.2, 1.0)),
                mk.box(mk.vadd(to, (0.050, 0.012, 0.215)), (0.010, 0.030, 0.018), "Mat_Steel_Dark"),
                mk.box(mk.vadd(to, (0.020, 0.060, 0.268)), (0.012, 0.012, 0.010), "Mat_White")])
    G.pivot("Ctl_Throttle", "Cockpit", to, th, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -40.0, "max": 0.0, "rest": 0.0, "detents": [-40.0, -8.0, 0.0], "positive": "lever_aft_closes"}})
    G.static("Throttle_Slot", "Cockpit", mk.box(P(tx, ts + 0.03, zc + 0.003), (0.040, 0.26, 0.006), "Mat_Panel_Black"), lod=False)
    ps, pz = 2.47, FLOOR + 0.13
    pd = []
    for q in (-1, 1):
        pd.append(mk.obox(P(q * 0.125, ps + 0.02, pz - 0.055), P(q * 0.125, ps - 0.030, pz + 0.075), 0.095, 0.018, "Mat_Steel_Dark", up=(0, 1, 0)))
        pd.append(mk.tube(P(q * 0.125, ps - 0.02, pz), P(q * 0.125, ps - 0.09, pz + 0.05), 0.012, 8, "Mat_Steel"))
    G.pivot("Ctl_Rudder_Pedals", "Cockpit", P(0, ps, pz), merge(pd), lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -12.0, "max": 12.0, "rest": 0.0, "positive": "right_pedal_forward"}})
    # undercarriage lever, left of the display [simulator photograph]
    go = on_panel(-0.300, 0.555, 0.004)
    gl = merge([mk.obox(go, mk.vadd(go, (0, -0.055, -0.010)), 0.012, 0.012, "Mat_Steel"),
                mk.tube(mk.vadd(go, (-0.010, -0.066, -0.012)), mk.vadd(go, (0.010, -0.066, -0.012)), 0.018, 18, "Mat_Lamp_White")])
    G.pivot("Ctl_Gear", "Cockpit", go, gl, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -50.0, "max": 0.0, "rest": 0.0, "detents": [-50.0, 0.0], "positive": "lever_down_extends"}})
    G.point("Pt_Hand_L", mk.vadd(to, (0.0, 0, 0.215)), parent="Cockpit")
    G.point("Pt_Hand_R", mk.vadd(o, (0, 0.01, 0.15)), parent="Cockpit")


def build_cockpit():
    build_tub()
    build_panel()
    build_helmet_display()
    build_seat()
    build_controls()
