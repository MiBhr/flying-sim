"""Cockpit of the MiG-29 (9-12A): analogue main panel, ILS-31 head-up display, head-down display,
centre stick, twin throttles on the left wall, K-36DM seat.

Sources: photographs cockpit_pl.jpg, hud_pl.jpg, seat_top.jpg, seat_right_console.jpg (Polish MiG-29,
English legends, knots and feet) and cockpit_overall.jpg, cockpit_stick.jpg, cockpit_left.jpg
(another 9-12). Positions on the panel were measured on cockpit_overall.jpg (0.72 mm per pixel across,
0.92 mm per pixel up the panel). Dial scales beyond what those photographs show are typical, not
copied from a manual (README "Plan coverage"). Same frame as geom.py.

The panel is modelled upright at station PANEL_S and then leaned forward by PANEL_TILT about its foot.
"""

import math

import geom as G
import sections as S
from lib import meshkit as mk
from lib.meshkit import lerp, merge

P = G.P

PANEL_S, PANEL_FOOT, PANEL_TOP = 3.745, 0.355, 0.835
PANEL_TILT = 12.0
FLOOR, CONSOLE = -0.040, 0.420
CON_X = 0.238  # inner edge of the consoles
TUB = (3.00, 5.30)
SEAT_S, SEAT_Z = 4.62, 0.360

INSIDE = []  # mesh nodes that build.py checks against the fuselage skin

# dial scales: (value, clock angle in degrees clockwise from 12 o'clock)
SCALES = {
    "airspeed_kt": [(0.0, 0.0), (100.0, 22.0), (400.0, 160.0), (900.0, 335.0)],
    "altitude_ft_1000": [(0.0, 0.0), (1000.0, 360.0)],  # one turn per 1000 ft
    "altitude_ft_10000": [(0.0, 0.0), (10000.0, 360.0)],
    "vertical_speed_fpm": [(-40000.0, -270.0), (-20000.0, -245.0), (-10000.0, -215.0), (-4000.0, -180.0), (0.0, -90.0), (4000.0, 0.0),
                           (10000.0, 35.0), (20000.0, 65.0), (40000.0, 90.0)],
    "mach": [(0.3, 25.0), (1.0, 150.0), (2.4, 335.0)],
    "alpha_deg": [(-5.0, -160.0), (0.0, -140.0), (30.0, -20.0)],
    "load_factor": [(-4.0, 165.0), (0.0, 127.0), (10.0, 15.0)],
    "rpm_percent": [(0.0, -150.0), (60.0, -30.0), (110.0, 120.0)],
    "egt_c": [(200.0, -135.0), (1000.0, 135.0)],
    "radio_altitude_ft": [(0.0, -150.0), (500.0, 0.0), (5000.0, 150.0)],
    "hour": [(0.0, 0.0), (12.0, 360.0)],
    "minute": [(0.0, 0.0), (60.0, 360.0)],
}

UNIT = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
_FOOT = (0.0, -PANEL_S, PANEL_FOOT)
_AX = tuple(mk.rot_point(a, (1.0, 0.0, 0.0), -PANEL_TILT, (0.0, 0.0, 0.0)) for a in G.IDENT)


def inside_static(name, mesh, parent="Cockpit", **kw):
    G.static(name, parent, mesh, **kw)
    INSIDE.append(name)
    return name


def on_panel(p):
    return mk.rot_point(p, (1.0, 0.0, 0.0), -PANEL_TILT, _FOOT)


def lean(m):
    return m.rotate((1.0, 0.0, 0.0), -PANEL_TILT, _FOOT)


def pnode(name, parent, kind="empty", origin=(0, 0, 0), mesh=None, **kw):
    """Node on the leaned panel; origin and mesh are given for the upright one."""
    G.node(name, parent, kind, origin=on_panel(origin), axes=_AX, mesh=None if mesh is None else lean(mesh), **kw)


def uv_of(key):
    u0, v0, u1, v1 = G.MUST["uv_dials"][key]
    return ((u0, v0), (u1, v0), (u1, v1), (u0, v1))


def face_quad(cx, cz, w, h, y, key=None, mat="Mat_Displays"):
    """Rectangle facing the pilot at depth y with the atlas picture `key`."""
    q = [(cx - w / 2, y, cz - h / 2), (cx + w / 2, y, cz - h / 2), (cx + w / 2, y, cz + h / 2), (cx - w / 2, y, cz + h / 2)]
    return mk.quad(*q, mat, UNIT if key is None else uv_of(key))


Y0 = -PANEL_S  # face of the panel


def bezel(cx, cz, r, d=0.012, mat="Mat_Panel_Black"):
    return mk.lathe([(r * 0.985, -0.001), (r * 0.985, d), (r * 1.09, d), (r * 1.13, d * 0.6), (r * 1.13, -0.001)], (cx, Y0, cz), (0, -1, 0), 28, mat,
                    hint=(0, 0, 1))


def needle(name, parent, key, cx, cz, r, y, unit, w=0.055, tail=0.22, tip=0.86, mat="Mat_White", quantity=None, wraps=False):
    """Needle over a dial; key: its scale in SCALES, also the quantity unless that is given."""
    o = (cx, y, cz)
    scale = SCALES[key]
    nd = mk.Mesh(mat)
    hw = r * w
    nd.v = [(cx + hw, y, cz - r * tail), (cx - hw, y, cz - r * tail), (cx - hw * 0.35, y, cz + r * tip), (cx + hw * 0.35, y, cz + r * tip)]
    nd.face((0, 3, 2, 1))
    pts = [{"value": v, "angle_deg": -a + 0.0} for v, a in scale]
    pnode(name, parent, origin=o, extras={"instrument": {"quantity": quantity or key, "unit": unit, "axis": "Z", "wraps": wraps, "scale": pts}})
    pnode(name + "_Mesh", name, "mesh", origin=o, mesh=nd, keep_normals=True, lod=False)


def gauge(name, key, cx, cz, r):
    body = merge([bezel(cx, cz, r), mk.disc((cx, Y0 - 0.002, cz), (0, -1, 0), r, 32, "Mat_Displays", G.MUST["uv_dials"][key])])
    pnode(name, "Cockpit", "mesh", origin=(cx, Y0, cz), mesh=body, keep_normals=True, lod=False)


def build_panel():
    zc = (PANEL_FOOT + PANEL_TOP) / 2
    out = [(-0.405, 0.03), (-0.405, 0.375), (-0.330, PANEL_TOP - PANEL_FOOT), (0.330, PANEL_TOP - PANEL_FOOT), (0.405, 0.375), (0.405, 0.03), (0.38, 0.0), (-0.38, 0.0)]
    face = [mk.plate(list(reversed(out)), 0.030, "Mat_Cockpit_Grey", (0.0, Y0 + 0.0155, PANEL_FOOT), (1, 0, 0), (0, 0, 1))]
    # joints between the panel's bays, white lines round the flight instruments [photo]
    for x in (-0.262, -0.128, 0.004, 0.255):
        face.append(mk.box((x, Y0 - 0.0005, zc - 0.075), (0.003, 0.002, 0.33), "Mat_Panel_Black" if x != 0.004 else "Mat_White"))
    face.append(mk.box((-0.062, Y0 - 0.0005, 0.570), (0.130, 0.002, 0.003), "Mat_White"))
    face.append(mk.box((0.008, Y0 - 0.006, 0.625), (0.022, 0.012, 0.105), "Mat_White"))  # emergency gear plate
    for x in (-0.255, -0.135, -0.12, 0.10, 0.245, 0.33):
        for z in (0.375, 0.56, 0.68):
            face.append(mk.disc((x, Y0 - 0.0008, z), (0, -1, 0), 0.0045, 8, "Mat_Steel"))
    pm = lean(merge(face))
    inside_static("Instrument_Panel", pm)

    gauge("Instr_ASI", "asi", -0.325, 0.606, 0.041)
    needle("Instr_ASI_Needle", "Instr_ASI", "airspeed_kt", -0.325, 0.606, 0.041, Y0 - 0.006, "kt")
    gauge("Instr_Altimeter", "alt", -0.325, 0.497, 0.041)
    needle("Instr_Altimeter_Long", "Instr_Altimeter", "altitude_ft_1000", -0.325, 0.497, 0.041, Y0 - 0.008, "ft", quantity="altitude_ft", wraps=True)
    needle("Instr_Altimeter_Short", "Instr_Altimeter", "altitude_ft_10000", -0.325, 0.497, 0.041, Y0 - 0.005, "ft", w=0.09, tip=0.55, quantity="altitude_ft", wraps=True)
    gauge("Instr_VSI", "vsi", -0.070, 0.632, 0.042)
    needle("Instr_VSI_Needle", "Instr_VSI", "vertical_speed_fpm", -0.070, 0.632, 0.042, Y0 - 0.006, "ft/min")
    gauge("Instr_Mach", "mach", -0.072, 0.507, 0.038)
    needle("Instr_Mach_Needle", "Instr_Mach", "mach", -0.072, 0.507, 0.038, Y0 - 0.006, "1")
    gauge("Instr_Clock", "clock", -0.060, 0.408, 0.036)
    needle("Instr_Clock_Hour", "Instr_Clock", "hour", -0.060, 0.408, 0.036, Y0 - 0.005, "h", w=0.09, tip=0.52, wraps=True)
    needle("Instr_Clock_Minute", "Instr_Clock", "minute", -0.060, 0.408, 0.036, Y0 - 0.007, "min", tip=0.80, wraps=True)
    gauge("Instr_Tacho", "tacho", 0.060, 0.624, 0.041)
    needle("Instr_Tacho_1", "Instr_Tacho", "rpm_percent", 0.060, 0.624, 0.041, Y0 - 0.005, "%", quantity="rpm_1_percent")
    needle("Instr_Tacho_2", "Instr_Tacho", "rpm_percent", 0.060, 0.624, 0.041, Y0 - 0.008, "%", tip=0.70, mat="Mat_Needle_Yellow", quantity="rpm_2_percent")
    gauge("Instr_Radio_Altimeter", "radalt", 0.148, 0.626, 0.036)
    needle("Instr_Radio_Altimeter_Needle", "Instr_Radio_Altimeter", "radio_altitude_ft", 0.148, 0.626, 0.036, Y0 - 0.006, "ft")
    for i, x in ((1, 0.062), (2, 0.136)):
        gauge(f"Instr_EGT_{i}", "egt", x, 0.523, 0.029)
        needle(f"Instr_EGT_{i}_Needle", f"Instr_EGT_{i}", "egt_c", x, 0.523, 0.029, Y0 - 0.006, "degC", w=0.07, quantity=f"egt_{i}_c")

    # attitude indicator: a drum shows the pitch, the aircraft symbol banks over it [photo cockpit_pl]
    cx, cz, r = -0.195, 0.622, 0.047
    y = Y0
    ring = []
    n = 36
    hw = r * 1.25
    d = 0.030
    for prof in ((0, 1.0), (d, 1.0), (d, None), (0, None)):
        rr = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c_, s_ = math.sin(a), math.cos(a)
            q = r * prof[1] if prof[1] else hw * min(1 / max(abs(c_), abs(s_)), 1.16)
            rr.append((cx + q * c_, y - prof[0], cz + q * s_))
        ring.append(rr)
    bz = mk.loft(ring, "Mat_Panel_Black")
    bz = G.outward(bz)
    u0, v0, u1, v1 = G.MUST["uv_dials"]["adi_face"]
    f = mk.Mesh("Mat_Displays")  # lower half of the face: the bank scale, a ring in front of the drum
    for k in range(25):
        a = math.radians(92 + 176 * k / 24)
        for q in (0.70, 1.0):
            f.v.append((cx + r * q * math.sin(a), y - 0.0275, cz + r * q * math.cos(a)))
    for k in range(24):
        q = (2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2)
        uv = tuple((lerp(u0, u1, 0.5 + (f.v[j][0] - cx) / (2 * r)), lerp(v0, v1, 0.5 + (f.v[j][2] - cz) / (2 * r))) for j in q)
        f.face(q, None, uv)
    for i in range(len(f.f)):
        if G.face_normal(f, i)[1] > 0:
            f.f[i], f.fuv[i] = tuple(reversed(f.f[i])), tuple(reversed(f.fuv[i]))
    pnode("Instr_ADI", "Cockpit", "mesh", origin=(cx, y, cz), mesh=merge([bz, f]), keep_normals=True, lod=False)
    rd, dc = 0.080, 0.056  # drum: radius, centre ahead of the panel's face
    o = (cx, y + dc, cz)
    drum = mk.Mesh("Mat_Displays")
    u0, v0, u1, v1 = G.MUST["uv_dials"]["adi_drum"]
    m_ = 48
    for k in range(m_ + 1):
        a = math.radians(-180 + 360 * k / m_)
        for sx in (-1, 1):
            drum.v.append((cx + sx * 0.0465, y + dc - rd * math.cos(a), cz + rd * math.sin(a)))
    for k in range(m_):
        va, vb = lerp(v0, v1, k / m_), lerp(v0, v1, (k + 1) / m_)
        drum.face((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2), None, ((u0, va), (u1, va), (u1, vb), (u0, vb)))
    pnode("Instr_ADI_Drum", "Instr_ADI", origin=o, extras={"instrument": {
        "quantity": "pitch_deg", "unit": "deg", "axis": "X", "wraps": True, "scale": [{"value": -90.0, "angle_deg": -90.0}, {"value": 90.0, "angle_deg": 90.0}]}})
    pnode("Instr_ADI_Drum_Mesh", "Instr_ADI_Drum", "mesh", origin=o, mesh=drum, keep_normals=True, lod=False)
    o = (cx, y - 0.0262, cz)
    sym = []
    for a, b in (((-0.86, 0.05), (-0.62, -0.10)), ((-0.62, -0.10), (-0.10, -0.10)), ((0.10, -0.10), (0.62, -0.10)), ((0.62, -0.10), (0.86, 0.05))):
        sym.append(mk.obox((cx + a[0] * r, o[1], cz + a[1] * r), (cx + b[0] * r, o[1], cz + b[1] * r), 0.0016, 0.0008, "Mat_White", up=(0, 1, 0)))
    sym.append(mk.torus((cx, o[1], cz), (0, 1, 0), 0.0045, 0.0007, 16, 4, "Mat_White"))
    pnode("Instr_ADI_Symbol", "Instr_ADI", origin=o, extras={"instrument": {
        "quantity": "roll_deg", "unit": "deg", "axis": "Z", "wraps": True, "scale": [{"value": -180.0, "angle_deg": 180.0}, {"value": 180.0, "angle_deg": -180.0}]}})
    pnode("Instr_ADI_Symbol_Mesh", "Instr_ADI_Symbol", "mesh", origin=o, mesh=merge(sym), keep_normals=True, lod=False)

    # horizontal situation indicator: compass card under a lubber mark
    cx, cz, w = -0.190, 0.487, 0.118
    pnode("Instr_HSI", "Cockpit", "mesh", origin=(cx, Y0, cz), keep_normals=True, lod=False, mesh=merge([
        mk.box((cx, Y0 - 0.003, cz), (w + 0.008, 0.006, w + 0.008), "Mat_Panel_Black"), face_quad(cx, cz, w, w, Y0 - 0.0065, "hsi_face")]))
    o = (cx, Y0 - 0.0075, cz)
    pnode("Instr_HSI_Card", "Instr_HSI", origin=o, extras={"instrument": {
        "quantity": "heading_deg", "unit": "deg", "axis": "Z", "wraps": True, "scale": [{"value": 0.0, "angle_deg": 0.0}, {"value": 360.0, "angle_deg": 360.0}]}})
    pnode("Instr_HSI_Card_Mesh", "Instr_HSI_Card", "mesh", origin=o, keep_normals=True, lod=False,
          mesh=mk.disc(o, (0, -1, 0), 0.046, 40, "Mat_Displays", G.MUST["uv_dials"]["hsi_card"]))
    pnode("Instr_HSI_Symbol", "Instr_HSI", "mesh", origin=o, keep_normals=True, lod=False, mesh=merge([
        mk.box((cx, o[1] - 0.001, cz), (0.030, 0.0008, 0.0015), "Mat_White"), mk.box((cx, o[1] - 0.001, cz - 0.001), (0.0015, 0.0008, 0.030), "Mat_White")]))

    # fuel quantity tape: a white bar that moves behind a slit
    cx, cz = 0.213, 0.567
    pnode("Instr_Fuel", "Cockpit", "mesh", origin=(cx, Y0, cz), keep_normals=True, lod=False, mesh=merge([
        mk.box((cx, Y0 - 0.003, cz), (0.056, 0.006, 0.140), "Mat_Panel_Black"), face_quad(cx, cz, 0.050, 0.134, Y0 - 0.0065, "fuel")]))
    for i, dx in ((1, 0.0),):
        o = (cx + dx, Y0 - 0.0075, cz - 0.055)
        pnode("Instr_Fuel_Pointer", "Instr_Fuel", origin=o, extras={"instrument": {
            "quantity": "fuel_kg", "unit": "kg", "axis": "Y", "wraps": False, "travel": True,
            "scale": [{"value": 0.0, "offset_m": 0.0}, {"value": 5500.0, "offset_m": 0.110}]}})
        pnode("Instr_Fuel_Pointer_Mesh", "Instr_Fuel_Pointer", "mesh", origin=o, keep_normals=True, lod=False, mesh=merge([
            mk.box((o[0] + 0.004, o[1], o[2]), (0.018, 0.0012, 0.0030), "Mat_Needle_Yellow")]))

    # fixed units: pictures on the panel
    fx = []
    for key, cx, cz, w, h, dd in (("flapgear", -0.292, 0.402, 0.074, 0.050, 0.006), ("hydraulic", 0.048, 0.452, 0.056, 0.046, 0.007),
                                  ("ramps", 0.112, 0.452, 0.056, 0.046, 0.007), ("annunciator", 0.202, 0.455, 0.052, 0.046, 0.005),
                                  ("ekran", 0.292, 0.592, 0.066, 0.130, 0.010), ("rwr", 0.288, 0.440, 0.076, 0.098, 0.010),
                                  ("caution", 0.366, 0.545, 0.066, 0.200, 0.012)):
        fx.append(mk.box((cx, Y0 - dd / 2, cz), (w + 0.006, dd, h + 0.006), "Mat_Panel_Black"))
        fx.append(face_quad(cx, cz, w, h, Y0 - dd - 0.0005, key))
    pnode("Panel_Units", "Cockpit", "mesh", origin=(0, Y0, zc), mesh=merge(fx), keep_normals=True, lod=False)

    # upper left: weapon panel leaned in, combined angle-of-attack and load-factor gauge
    fx = [mk.box((-0.296, Y0 - 0.012, 0.740), (0.196, 0.024, 0.112), "Mat_Panel_Black"), face_quad(-0.296, 0.740, 0.190, 0.106, Y0 - 0.0245, "wcs")]
    for i, (a, b) in enumerate(((60, 160), (175, 170), (330, 190), (100, 60), (205, 85), (350, 60))):  # atlas pixels of the slot
        x, z = -0.296 + (a / 512 - 0.5) * 0.190, 0.740 + (b / 256 - 0.5) * 0.106
        if i % 2 == 0:
            fx.append(mk.tube((x, Y0 - 0.024, z), (x, Y0 - 0.042, z), 0.009, 14, "Mat_Panel_Black"))
            fx.append(mk.box((x, Y0 - 0.043, z), (0.004, 0.006, 0.018), "Mat_White"))
        else:
            fx.append(mk.tube((x, Y0 - 0.024, z), (x, Y0 - 0.044, z + 0.010), 0.0025, 8, "Mat_Chrome"))
    pnode("Weapon_Panel", "Cockpit", "mesh", origin=(-0.296, Y0, 0.740), mesh=merge(fx), keep_normals=True, lod=False)
    gauge("Instr_Alpha_G", "alphag", -0.165, 0.752, 0.031)
    needle("Instr_Alpha_Needle", "Instr_Alpha_G", "alpha_deg", -0.165, 0.752, 0.031, Y0 - 0.005, "deg", tail=0.0, w=0.07, tip=0.75, mat="Mat_White")
    needle("Instr_G_Needle", "Instr_Alpha_G", "load_factor", -0.165, 0.752, 0.031, Y0 - 0.007, "1", tail=0.0, w=0.05, tip=0.66, mat="Mat_Needle_Yellow")
    pnode("Master_Caution", "Cockpit", "mesh", origin=(-0.120, Y0, 0.808), mesh=merge([
        mk.tube((-0.120, Y0, 0.808), (-0.120, Y0 - 0.022, 0.808), 0.012, 16, "Mat_Lamp_Red")]), keep_normals=True, lod=False)

    # below the head-up display: its control panel between two recorders [photo]
    fx = [mk.box((0.022, Y0 - 0.018, 0.732), (0.200, 0.036, 0.060), "Mat_Cockpit_Grey"), face_quad(0.022, 0.732, 0.195, 0.056, Y0 - 0.0365, "hudpanel"),
          mk.box((-0.104, Y0 - 0.030, 0.742), (0.050, 0.060, 0.085), "Mat_Panel_Black"), mk.box((-0.104, Y0 - 0.061, 0.750), (0.022, 0.003, 0.042), "Mat_Steel"),
          mk.tube((-0.045, Y0 - 0.036, 0.732), (-0.045, Y0 - 0.052, 0.732), 0.012, 16, "Mat_Panel_Black"),
          mk.tube((0.085, Y0 - 0.036, 0.732), (0.085, Y0 - 0.054, 0.732), 0.010, 16, "Mat_Panel_Black")]
    pnode("Hud_Control_Panel", "Cockpit", "mesh", origin=(0.0, Y0, 0.727), mesh=merge(fx), keep_normals=True, lod=False)

    # head-down display with its hood, upper right
    cx, cz, w, h = 0.235, 0.735, 0.134, 0.104
    hood = [mk.box((cx, Y0 - 0.020, cz), (w + 0.030, 0.040, h + 0.030), "Mat_Panel_Black")]
    top = [(cx - w / 2 - 0.018, Y0 - 0.04, cz + h / 2 + 0.017), (cx + w / 2 + 0.018, Y0 - 0.04, cz + h / 2 + 0.017)]
    hood.append(mk.obox((cx, Y0 - 0.04, top[0][2]), (cx, Y0 - 0.115, top[0][2] - 0.004), w + 0.036, 0.005, "Mat_Panel_Black"))
    for sx in (-1, 1):
        hood.append(mk.plate([(0.0, -h / 2), (0.0, h / 2 + 0.017), (0.075, h / 2 + 0.013)], 0.004, "Mat_Panel_Black", (cx + sx * (w / 2 + 0.016), Y0 - 0.04, cz),
                             (0, -1, 0), (0, 0, 1)))
    pnode("HDD_Housing", "Cockpit", "mesh", origin=(cx, Y0, cz), mesh=merge(hood), keep_normals=True, lod=False)
    pnode("Display_HDD", "Cockpit", "mesh", origin=(cx, Y0 - 0.0415, cz), mesh=face_quad(cx, cz, w, h, Y0 - 0.0415, None, "Mat_Screen"), keep_normals=True, lod=False)

    # pedestal between the pilot's feet under the panel
    fx = [mk.box((0.0, Y0 - 0.005, 0.225), (0.150, 0.050, 0.265), "Mat_Cockpit_Grey"), face_quad(0.0, 0.225, 0.140, 0.250, Y0 - 0.0305, "pedestal")]
    inside_static("Pedestal", lean(merge(fx)), keep_normals=True, lod=False)

    # coaming: black deck from the windscreen's frame to the panel's top edge
    rows = []
    for k in range(9):
        s = lerp(2.945, PANEL_S - 0.085, k / 8)
        xs, zs = S.half(s)[S.KS]
        crown = min(G.pchip(s, [(2.93, 0.823), (3.2, 0.880), (3.66, 0.900)]), S.pchip(s, S.ZT) - 0.004)
        rows.append([((xs - 0.012) * math.cos(math.pi * i / 14), -s, zs - 0.006 + (crown - zs + 0.006) * max(math.sin(math.pi * i / 14), 0.0) ** 0.55) for i in range(15)])
    last = rows[-1]
    rows.append([(x * 0.98, y - 0.018, z - 0.016) for x, y, z in last])
    rows.append([(x * 0.97, y - 0.016, z - 0.050) for x, y, z in last])
    m = mk.loft(rows, "Mat_Panel_Black", closed=False)
    if G.face_normal(m, 7)[2] < 0:
        G.flip(m)
    m.smooth_angle = 50.0
    G.static("Coaming", "Cockpit", m, keep_normals=True)


def build_hud():
    """ILS-31 [photos cockpit_overall.jpg, hud_pl.jpg]: housing with a yellow-edged lens, two black
    posts and a hood that carry the inclined combiner glass."""
    b = "Mat_Panel_Black"
    z = 0.888
    body = [mk.box(P(0.0, 3.56, z + 0.012), (0.205, 0.30, 0.075), b), mk.tube(P(-0.095, 3.700, z + 0.020), P(0.095, 3.700, z + 0.020), 0.034, 20, b),
            mk.tube(P(0.0, 3.60, z + 0.048), P(0.0, 3.60, z + 0.056), 0.086, 32, "Mat_Needle_Yellow"),
            mk.disc(P(0.0, 3.60, z + 0.0565), (0, 0, 1), 0.079, 32, "Mat_Lens", up=(0, 1, 0))]
    for sx in (-1, 1):
        body.append(mk.obox(P(sx * 0.108, 3.690, z), P(sx * 0.108, 3.600, 1.158), 0.008, 0.040, b, up=(0, 1, 0)))
    arc = [P(0.108 * math.sin(math.radians(a)) / math.sin(math.radians(40)), 3.600, 1.158 + 0.045 * (math.cos(math.radians(a)) - math.cos(math.radians(40))) / (1 - math.cos(math.radians(40))))
           for a in range(-40, 41, 8)]
    for p, q in zip(arc, arc[1:]):
        body.append(mk.obox(p, q, 0.060, 0.006, b, up=(0, 1, 0)))
    body.append(mk.box(P(-0.150, 3.62, z + 0.045), (0.060, 0.070, 0.050), b))  # camera, warning lamps
    body.append(mk.box(P(0.170, 3.66, z + 0.075), (0.105, 0.050, 0.130), b))  # radio control unit on the coaming
    for i in range(3):
        for j in range(4):
            body.append(mk.box(P(0.140 + 0.030 * i, 3.6865, z + 0.030 + 0.028 * j), (0.016, 0.004, 0.012), "Mat_Steel_Dark"))
    m = merge(body)
    m.smooth_angle = 35.0
    G.static("HUD_Unit", "Cockpit", m)
    a, t = (3.690, z + 0.070), (3.598, 1.160)
    q = [P(-0.101, *a), P(0.101, *a), P(0.101, *t), P(-0.101, *t)]
    c = P(0.0, (a[0] + t[0]) / 2, (a[1] + t[1]) / 2)
    G.node("HUD_Combiner", "Cockpit", "mesh", origin=c, mesh=mk.quad(*q, "Mat_Glass_Hud", UNIT), keep_normals=True, lod=False)
    q2 = [mk.vadd(p, (0.0, -0.0015, 0.0)) for p in q]
    G.node("Display_HUD", "Cockpit", "mesh", origin=c, mesh=mk.quad(*q2, "Mat_Hud_Symbols", UNIT), keep_normals=True, lod=False)


def wall_row(s):
    """Half section of the tub from the sill down: sill, wall, console, floor."""
    xs, zs = S.half(s)[S.KS]
    xw = min(S.body_x(s, 0.62) - 0.035, 0.425)
    xu = min(xw, S.body_x(s, 0.70) - 0.030)
    return [(xs - 0.012, zs - 0.004), (min(xs - 0.004, S.body_x(s, zs - 0.045) - 0.02), zs - 0.045), (xu, 0.70), (xw, CONSOLE), (CON_X, CONSOLE), (CON_X, FLOOR)]


def build_tub():
    m = mk.Mesh("Mat_Cockpit_Grey")
    ss = G.stations(*TUB, 0.12)
    for sx in (1.0, -1.0):
        rows = [[(sx * x, -s, z) for x, z in wall_row(s)] for s in ss]
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(5):
                f = (r0[k], r1[k], r1[k + 1], r0[k + 1])
                m.add(mk.quad(*(f if sx < 0 else reversed(f)), "Mat_Panel_Black" if k == 0 else "Mat_Cockpit_Grey"))
        for k in range(4):  # frames on the walls
            s = 3.95 + 0.33 * k
            m.add(mk.obox(P(sx * (wall_row(s)[2][0] - 0.006), s, 0.70), P(sx * (wall_row(s)[2][0] - 0.006), s, CONSOLE), 0.020, 0.012, "Mat_Cockpit_Grey", up=(0, 1, 0)))
    m.add(mk.quad(P(-CON_X, TUB[1], FLOOR), P(CON_X, TUB[1], FLOOR), P(CON_X, TUB[0], FLOOR), P(-CON_X, TUB[0], FLOOR), "Mat_Floor"))
    for s, hw, z1 in ((TUB[0], 0.25, 0.55), (TUB[1], 0.34, 0.99)):
        m.add(mk.box(P(0.0, s, (FLOOR + z1) / 2), (2 * hw, 0.02, z1 - FLOOR), "Mat_Cockpit_Grey"))
    m.smooth_angle = 25.0
    inside_static("Cockpit_Tub", m, keep_normals=True)
    # deck behind the seat, under the hood's metal rear part
    rows = []
    for s in G.stations(TUB[1] - 0.02, G.COCKPIT[1] - 0.003, 0.11):
        xs, zs = S.half(s)[S.KS]
        rows.append([((xs - 0.004) * lerp(-1, 1, i / 8), -s, zs - 0.004) for i in range(9)])
    d = mk.loft(rows, "Mat_Panel_Black", closed=False)
    if G.face_normal(d, 3)[2] < 0:
        G.flip(d)
    d.add(mk.box(P(0.0, 5.50, 1.085), (0.30, 0.26, 0.06), "Mat_Panel_Black"))
    G.static("Rear_Deck", "Cockpit", d, keep_normals=True)

    # console and wall panels
    pan = []
    for sx in (-1, 1):
        for i, (a, b) in enumerate(((3.86, 4.16), (4.18, 4.48), (4.50, 4.80))):
            xa, xb = sorted((sx * (CON_X + 0.008), sx * (CON_X + 0.172)))
            pan.append(mk.quad(P(xa, b, CONSOLE + 0.004), P(xb, b, CONSOLE + 0.004), P(xb, a, CONSOLE + 0.004), P(xa, a, CONSOLE + 0.004), "Mat_Displays",
                               uv_of(f"console_{'L' if sx < 0 else 'R'}{i + 1}")))
        x = sx * (wall_row(4.4)[2][0] - 0.0125)
        ends = (P(x, 4.70, 0.445), P(x, 3.98, 0.445), P(x, 3.98, 0.690), P(x, 4.70, 0.690))
        q = ends if sx < 0 else (ends[1], ends[0], ends[3], ends[2])
        pan.append(mk.quad(*q, "Mat_Displays", uv_of("wall_L" if sx < 0 else "wall_R")))
        for k in range(7):  # knobs and switches on the consoles
            s = 3.92 + 0.13 * k
            kx = sx * (CON_X + 0.045 + 0.075 * (k % 2))
            pan.append(mk.tube(P(kx, s, CONSOLE + 0.004), P(kx, s, CONSOLE + 0.022), 0.009, 12, "Mat_Panel_Black"))
            pan.append(mk.tube(P(kx + sx * 0.03, s + 0.04, CONSOLE + 0.004), P(kx + sx * 0.03, s + 0.036, CONSOLE + 0.024), 0.0025, 6, "Mat_Chrome"))
    G.static("Console_Panels", "Cockpit", merge(pan), keep_normals=True, lod=False)
    # yellow and red canopy jettison handle, right sill [photo]
    G.static("Canopy_Handle", "Cockpit", merge([mk.obox(P(0.392, 3.98 + 0.05 * k, 0.755), P(0.392, 4.03 + 0.05 * k, 0.755), 0.024, 0.024, "Mat_Needle_Yellow" if k % 2 else "Mat_Lamp_Red")
                                              for k in range(6)]), lod=False)


def build_seat():
    """K-36DM [photos seat_top.jpg, seat_right_console.jpg; station of the headrest from the side view]."""
    b, g = "Mat_Panel_Black", "Mat_Seat_Grey"
    s, z = SEAT_S, SEAT_Z
    lean_ = 0.30  # back of the seat, about 17 deg

    def at(dz, ds=0.0):
        return s + ds + lean_ * dz
    top = 1.150 - z
    out = [mk.box(P(0, s - 0.20, z - 0.07), (0.42, 0.46, 0.12), g), mk.box(P(0, s - 0.19, z + 0.020), (0.37, 0.43, 0.055), "Mat_Cushion"),
           mk.obox(P(0, at(0.05, -0.03), z + 0.05), P(0, at(0.52, -0.03), z + 0.52), 0.37, 0.085, "Mat_Cushion", up=(0, 1, 0)),
           mk.obox(P(0, at(0.0, 0.07), z - 0.10), P(0, at(top - 0.06, 0.07), z + top - 0.06), 0.34, 0.080, g, up=(0, 1, 0))]
    # headrest box with its cushion; stabilising booms' cylinders beside it
    out.append(mk.obox(P(0, at(0.55, 0.01), z + 0.55), P(0, at(top, 0.01), z + top), 0.27, 0.15, b, up=(0, 1, 0)))
    out.append(mk.obox(P(0, at(0.59, -0.085), z + 0.59), P(0, at(top - 0.03, -0.085), z + top - 0.03), 0.22, 0.05, "Mat_Cushion", up=(0, 1, 0)))
    for sx in (-1, 1):
        out.append(mk.tube(P(sx * 0.165, at(0.40, 0.035), z + 0.40), P(sx * 0.165, at(top + 0.03, 0.035), z + top + 0.03), 0.027, 16, "Mat_Steel_Dark"))
        out.append(mk.obox(P(sx * 0.222, s - 0.36, z + 0.02), P(sx * 0.222, s + 0.05, z + 0.05), 0.022, 0.12, g))
        out.append(mk.obox(P(sx * 0.205, s - 0.40, z - 0.02), P(sx * 0.190, s - 0.50, z - 0.05), 0.055, 0.085, b))  # leg restraints
        out.append(mk.obox(P(sx * 0.085, at(0.56, -0.085), z + 0.56), P(sx * 0.070, at(0.10, -0.085), z + 0.10), 0.045, 0.008, "Mat_Strap", up=(0, 1, 0)))
        out.append(mk.obox(P(sx * 0.180, s - 0.04, z + 0.10), P(sx * 0.035, s - 0.12, z + 0.085), 0.045, 0.008, "Mat_Strap"))
        # red double firing handle
        c = P(sx * 0.040, s - 0.425, z + 0.105)
        loop = [mk.vadd(c, (sx * 0.034 * math.sin(math.radians(a)) * 1.15, 0.012 * math.cos(math.radians(a)), 0.050 * math.cos(math.radians(a)))) for a in range(-180, 181, 24)]
        out.append(mk.polytube(loop, 0.008, 8, "Mat_Lamp_Red"))
    out.append(mk.box(P(0, s - 0.415, z + 0.035), (0.13, 0.05, 0.055), g))
    out.append(mk.box(P(0, s - 0.443, z + 0.035), (0.075, 0.004, 0.040), "Mat_Strap"))
    m = merge(out)
    m.smooth_angle = 35.0
    G.static("Seat_K36DM", "Cockpit", m)


def build_controls():
    b = "Mat_Panel_Black"
    # stick: column from the floor, bent grip with its cluster of buttons [photo cockpit_stick.jpg]
    o = P(0.0, 4.02, FLOOR + 0.06)
    col = [mk.vadd(o, v) for v in ((0, 0, 0), (0, -0.02, 0.28), (0, -0.03, 0.40), (0, -0.045, 0.47))]
    st = [mk.polytube(col, 0.019, 14, b), mk.tube(mk.vadd(o, (0, 0, -0.05)), mk.vadd(o, (0, 0, 0.03)), 0.045, 18, b)]
    grip = [mk.vadd(o, v) for v in ((0, -0.045, 0.47), (0, -0.060, 0.53), (0, -0.058, 0.59), (-0.005, -0.045, 0.635))]
    st.append(mk.polytube(grip, 0.021, 16, b))
    hd = mk.vadd(o, (-0.012, -0.036, 0.655))
    st.append(mk.obox(mk.vadd(hd, (-0.040, 0.012, -0.004)), mk.vadd(hd, (0.040, 0.012, 0.006)), 0.055, 0.048, b))
    for dx, dz, mat, r in ((-0.030, 0.012, "Mat_Lamp_Red", 0.009), (0.0, 0.018, "Mat_Steel", 0.011), (0.030, 0.012, "Mat_Lamp_Green", 0.008), (-0.032, -0.018, "Mat_Steel", 0.012),
                           (0.006, -0.022, "Mat_White", 0.007)):
        c = mk.vadd(hd, (dx, -0.016, dz))
        st.append(mk.tube(c, mk.vadd(c, (0, -0.014, 0.003)), r + 0.004, 14, b))
        st.append(mk.tube(mk.vadd(c, (0, -0.012, 0.002)), mk.vadd(c, (0, -0.019, 0.004)), r, 12, mat))
    st.append(mk.polytube([mk.vadd(o, v) for v in ((-0.012, -0.030, 0.42), (-0.035, 0.010, 0.47), (-0.040, 0.012, 0.56))], 0.006, 8, b))  # brake lever
    m = merge(st)
    m.smooth_angle = 40.0
    G.pivot("Ctl_Stick", "Cockpit", o, m, lod=False, extras={"control": {
        "axes": [{"axis": "X", "unit": "deg", "min": -13.0, "max": 13.0, "rest": 0.0, "positive": "stick_aft"},
                 {"axis": "Z", "unit": "deg", "min": -11.0, "max": 11.0, "rest": 0.0, "positive": "stick_left"}]}})
    # throttles: two grips side by side on the left wall
    for i, (side, tx) in enumerate((("L", -0.350), ("R", -0.300))):
        to = P(tx, 4.17, 0.30)
        th = merge([mk.obox(to, mk.vadd(to, (0, 0, 0.20)), 0.012, 0.030, "Mat_Steel_Dark", up=(0, 1, 0)),
                    mk.tube(mk.vadd(to, (-0.022, 0, 0.225)), mk.vadd(to, (0.022, 0, 0.225)), 0.030, 20, b),
                    mk.tube(mk.vadd(to, (0.022, 0, 0.225)), mk.vadd(to, (0.0235, 0, 0.225)), 0.024, 20, "Mat_Steel" if i else b)]
                   + ([mk.tube(mk.vadd(to, (0.010, -0.026, 0.235)), mk.vadd(to, (0.010, -0.036, 0.238)), 0.007, 10, "Mat_White"),
                       mk.tube(mk.vadd(to, (-0.006, -0.026, 0.215)), mk.vadd(to, (-0.006, -0.036, 0.216)), 0.007, 10, "Mat_Steel")] if i else []))
        th.smooth_angle = 35.0
        G.pivot(f"Ctl_Throttle_{side}", "Cockpit", to, th, lod=False, extras={"control": {
            "axis": "X", "unit": "deg", "min": -48.0, "max": 0.0, "rest": 0.0, "detents": [-48.0, -34.0, -6.0, 0.0], "positive": "lever_aft_closes"}})
    G.static("Throttle_Slot", "Cockpit", mk.box(P(-0.325, 4.07, CONSOLE + 0.006), (0.115, 0.36, 0.008), b), lod=False)
    # pedals
    ps, pz = 3.42, 0.115
    pd = []
    for q in (-1, 1):
        pd.append(mk.obox(P(q * 0.135, ps + 0.03, pz - 0.10), P(q * 0.135, ps - 0.03, pz + 0.10), 0.105, 0.018, "Mat_Steel_Dark", up=(0, 1, 0)))
        pd.append(mk.tube(P(q * 0.135, ps, pz), P(q * 0.135, ps - 0.10, pz + 0.05), 0.013, 8, "Mat_Steel"))
    G.pivot("Ctl_Rudder_Pedals", "Cockpit", P(0, ps, pz), merge(pd), lod=False, extras={"control": {
        "axis": "Y", "unit": "deg", "min": -12.0, "max": 12.0, "rest": 0.0, "positive": "right_pedal_forward"}})
    # undercarriage lever, lower left of the panel
    go = on_panel((-0.375, Y0 - 0.004, 0.470))
    gl = merge([mk.obox(go, mk.vadd(go, (0, -0.060, -0.020)), 0.010, 0.010, "Mat_Steel"),
                mk.tube(mk.vadd(go, (-0.009, -0.068, -0.022)), mk.vadd(go, (0.009, -0.068, -0.022)), 0.017, 18, "Mat_White")])
    G.pivot("Ctl_Gear", "Cockpit", go, gl, lod=False, extras={"control": {
        "axis": "X", "unit": "deg", "min": -50.0, "max": 0.0, "rest": 0.0, "detents": [-50.0, 0.0], "positive": "lever_down_extends"}})
    # flap buttons and the brake parachute's button on the left wall [cockpit_left.jpg]
    G.static("Left_Wall_Buttons", "Cockpit", merge(
        [mk.box(P(-0.402, 3.98 + 0.045 * k, 0.60), (0.012, 0.026, 0.020), ("Mat_Lamp_Red", "Mat_White", "Mat_Steel")[k]) for k in range(3)]), lod=False)
    G.point("Pt_Hand_L", P(-0.325, 4.17, 0.525), parent="Cockpit")
    G.point("Pt_Hand_R", mk.vadd(o, (0.0, -0.06, 0.56)), parent="Cockpit")


def build_cockpit():
    build_tub()
    build_panel()
    build_hud()
    build_seat()
    build_controls()
