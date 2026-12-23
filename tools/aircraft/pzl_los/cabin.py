"""Interior of the PZL.37B Łoś (pzl_los) outside the pilot's station: commander's place in the nose, fuel tanks, bomb
bays and bombs, passage, radio operator's and gunners' stations, frames and bulkheads.

Arrangement after the cutaway drawing of the 37A (cutaway_37a_chmielewska.gif, its item numbers are quoted) and the
structure pages of the book plan; what they do not show is marked [assumed]. Same frame as geom.py.
"""

import math

import cockpit as C
import geom as G
import geom_body as B
import plan_data as P
from cockpit import EQUIP, LAMPS, _cushion, inside_static
from lib import meshkit as mk
from lib.meshkit import lerp, merge

NOSE_FLOOR, DECK, REAR_FLOOR = -0.52, -0.24, -0.60
BAY = (P.BOMB_S[0] - 0.10, P.BOMB_S[1] + 0.06)
FUEL_KG_L = P.FUEL_KG / sum(P.TANKS_L[k] * n for k, n in (("front", 1), ("wing", 2), ("nacelle", 2)))


def hw(s0, s1, z0, z1, margin):
    """Largest half width inside the skin over a range of stations and heights."""
    return min(B.fus_x_at(lerp(s0, s1, i / 8), lerp(z0, z1, j / 4)) for i in range(9) for j in range(5)) - margin


def floor(name, s0, s1, z, mat="Mat_Floor", half=None):
    """Floor from wall to wall: its edge follows the skin."""
    st = G.stations(s0, s1, 0.10)
    w = [min(hw(s, s, z - 0.010, z, 0.008), half or 9.0) for s in st]
    edge = [(x, -s) for x, s in zip(w, st)] + [(-x, -s) for x, s in zip(w[::-1], st[::-1])]
    return inside_static(name, mk.plate(edge, 0.010, mat, origin=(0.0, 0.0, z - 0.005)))


def former(s, depth, keep=None, n=52):
    """Frame of the fuselage: a channel inside the skin; keep(x, z) leaves out windows, doors and openings."""
    zt, zb = B.fus_zt(s), B.fus_zb(s)
    zc = (zt + zb) / 2
    ring = B.full_ring(s)
    step = max(1, len(ring) // n)
    a = []
    for d in (0.010, 0.010 + depth):
        row = []
        for p in ring[::step]:
            v = (p[0], p[2] - zc)
            ln = math.hypot(*v) or 1.0
            row.append((v[0] * (1 - d / ln), zc + v[1] * (1 - d / ln)))
        a.append(row)
    m = mk.Mesh("Mat_Interior")
    k = len(a[0])
    for dy in (-0.010, 0.010):
        for row in a:
            m.v += [(x, -s + dy, z) for x, z in row]
    for j in range(k):
        i = (j + 1) % k
        if keep and not (keep(*a[0][j]) and keep(*a[0][i])):
            continue
        m.face((j, i, k + i, k + j))
        m.face((2 * k + j, 3 * k + j, 3 * k + i, 2 * k + i))
        m.face((k + j, k + i, 3 * k + i, 3 * k + j))
    m.smooth_angle = 30.0
    return m


def bulkhead(s, z0, z1, openings=(), d=0.014):
    zs = [lerp(z0, z1, k / 14) for k in range(15)]
    out = [(max(B.fus_x_at(s, z) - d, 0.02), z) for z in zs]
    m = mk.plate(out + [(-x, z) for x, z in reversed(out)], 0.006, "Mat_Interior", origin=(0, -s, 0), u=(1, 0, 0), v=(0, 0, 1))
    m.fm = ["Mat_Interior"] * len(m.f)
    for x0, za, x1, zb in openings:
        G.cut(m, G.prism(G.rounded(x0, za, x1, zb, 0.07), "y"), "open")
        _, m = G.take(m, "open")
    m.smooth_angle = 30.0
    return m


def _structure():
    f1, f3 = P.NOSE_FRAMES[1], P.NOSE_FRAMES[3]

    def keep(s):
        def ok(x, z):
            if s < f1 + 0.03 or (s < f3 + 0.03 and z > -0.05):
                return False  # glazing of the nose has frames of its own
            if P.SCREEN[0] - 0.05 < s < P.CANOPY[2] + 0.02 and z > P.CANOPY_Z[0] - 0.06:
                return False
            if P.SHIELD[0] - 0.02 < s < P.PIT[1] + 0.04 and z > P.la(0.60):
                return False
            if P.BOMB_S[0] - 0.02 < s < P.BOMB_S[1] + 0.02 and z < -0.55:
                return False
            if P.TUB[0] - 0.02 < s < P.TUB[1] + 0.02 and z < -0.2 and abs(x) < 0.33:
                return False
            return True
        return ok
    st = [1.50, 1.82, 2.10, 2.50, 2.90, 3.20, 3.52, 3.95, 4.35, 4.75, 5.15, 5.55, 5.95, 6.32, 6.60, 7.16, 7.52, 7.88, 8.22, 8.60, 8.95, 9.38, 9.80, 10.25, 10.70, 11.15, 11.55]
    inside_static("Fuselage_Frames", merge([former(s, 0.038 if s < 9.5 else 0.026, keep(s)) for s in st]), lod=False)
    lines = []
    for f in (28.0, 8.0, -14.0, -38.0):
        for sx in (-1.0, 1.0):
            pts = []
            for s in G.stations(P.BOMB_S[1] + 0.15, 11.4, 0.55):
                a = math.radians(f)
                m, w = B._mid(s), B._HW(s)
                h = (B._TOP(s) - m) if f > 0 else (m - B._BOT(s))
                x, z = (w - 0.020) * math.cos(a), m + (h - 0.020) * math.sin(a)
                z = min(z, B.fus_zt(s) - 0.03)
                pts.append((sx * min(x, B.fus_x_at(s, z) - 0.012), -s, z))
            lines.append(mk.polytube(pts, 0.007, 4, "Mat_Interior"))
    inside_static("Stringers", merge(lines), lod=False)
    door = (-0.23, DECK + 0.05, 0.23, 0.98)
    walls = [bulkhead(3.53, -0.88, 1.10, [door]), bulkhead(BAY[1] + 0.02, -0.86, 1.10, [door]), bulkhead(9.95, B.fus_zb(9.95) + 0.03, B.fus_zt(9.95) - 0.03, [(-0.17, -0.30, 0.17, 0.30)]),
             bulkhead(1.90, -0.80, -0.38)]
    inside_static("Bulkheads", merge(walls), True)
    spars = []  # the wing runs through under the passage
    for s in (3.40, BAY[1] - 0.02):
        w = hw(s - 0.03, s + 0.03, -0.52, DECK - 0.05, 0.02)
        spars += [mk.box((0, -s, -0.28), (2 * w, 0.06, 0.03), "Mat_Interior"), mk.box((0, -s, -0.53), (2 * w, 0.06, 0.03), "Mat_Interior"), mk.box((0, -s, -0.405), (2 * w, 0.008, 0.25), "Mat_Interior")]
    inside_static("Wing_Carry_Through", merge(spars), True)
    cables = []  # control cables along the port wall to the tail [cutaway: item 45]
    for i, z in enumerate((-0.12, -0.08, -0.04)):
        cables.append(mk.polytube([(-(B.fus_x_at(s, z) - 0.045), -s, z) for s in G.stations(3.6, 11.6, 0.8)], 0.0028, 5, "Mat_Steel", caps=False))
    inside_static("Control_Cables", merge(cables), lod=False)


def _tanks():
    """Published contents; the places after the cutaway (items 21, 35, 37), the shapes [assumed]."""
    names = []
    rings = []
    for s in G.stations(2.12, 3.36, 0.31):
        ring = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            c, q = math.cos(a), math.sin(a)
            z = lerp(-0.86, C.FLOOR - 0.03, 0.5 + 0.5 * math.copysign(abs(q) ** 0.4, q))
            z = max(z, B.fus_zb(s) + 0.035)
            ring.append((min(0.50, B.fus_x_at(s, z) - 0.035) * math.copysign(abs(c) ** 0.4, c), -s, z))
        rings.append(ring)
    m = mk.loft(rings, "Mat_Alu", cap_start=True, cap_end=True)
    m.smooth_angle = 30.0
    G.static("Fuel_Tank_Front", "Exterior", m, lod=False)
    names.append("Fuel_Tank_Front")

    def cell(x0, x1, s0, s1, d=0.045):
        rings = []
        for x in G.stations(x0, x1, 0.4):
            ss = G.stations(s0, s1, 0.2)
            rings.append([(x, -s, G.wing_surface_z(x, s, True) - d) for s in ss] + [(x, -s, G.wing_surface_z(x, s, False) + d) for s in ss[::-1]])
        t = mk.loft(rings, "Mat_Alu", cap_start=True, cap_end=True)
        t.smooth_angle = 30.0
        return t
    wing = cell(P.JOINT_X + 0.06, P.JOINT_X + 1.05, 3.78, 4.62)
    nac = mk.box((P.NAC_X, -3.98, P.THRUST_Z + 0.41), (0.46, 0.72, 0.17), "Mat_Alu")

    def make(side, sx):
        G.static(f"Fuel_Tank_Wing_{side}", "Exterior", G.sided(wing, sx), lod=False)
        G.static(f"Fuel_Tank_Nacelle_{side}", "Exterior", G.sided(nac, sx), lod=False)
        names.extend([f"Fuel_Tank_Wing_{side}", f"Fuel_Tank_Nacelle_{side}"])
    G.both(make)
    G.MUST["fuel_tank_nodes"] = names
    G.MUST["tank_litres"] = {"front": P.TANKS_L["front"], "wing_each": P.TANKS_L["wing"], "nacelle_each": P.TANKS_L["nacelle"]}


def _drum(c, axis):
    """Drum magazine of the wz. 37 machine gun, 91 rounds."""
    return mk.lathe([(0.03, -0.028), (0.135, -0.028), (0.14, -0.018), (0.14, 0.018), (0.13, 0.026), (0.03, 0.030)], c, axis, 24, "Mat_Steel_Dark")


def _nose():
    """Commander: bombardier, navigator and nose gunner in one [items 1 to 9]."""
    floor("Floor_Nose", 0.80, 1.88, NOSE_FLOOR)
    x = 0.12
    seat = [_cushion((x, -1.52, -0.16), 0.36, 0.36, 0.07, "Mat_Leather"), mk.box((x, -1.52, -0.20), (0.34, 0.34, 0.015), "Mat_Seat")]
    seat += [mk.tube((x + a, -1.52 + b, -0.20), (x + a * 1.1, -1.52 + b * 1.1, NOSE_FLOOR), 0.012, 8, "Mat_Steel_Dark") for a in (-0.14, 0.14) for b in (-0.14, 0.14)]
    inside_static("Seat_Commander", merge(seat), True)
    # bombsight PZO RH-32 on its bracket over the lower panes [item 5; simplified outline]
    c = (-0.02, -0.60, -0.36)
    sight = merge([mk.tube(c, mk.vadd(c, (0, 0, 0.13)), 0.030, 16, "Mat_Black"), mk.box(mk.vadd(c, (0, 0, 0.02)), (0.11, 0.09, 0.06), "Mat_Black"),
                   mk.tube(mk.vadd(c, (0, 0, 0.13)), mk.vadd(c, (0, -0.05, 0.22)), 0.017, 14, "Mat_Black"), mk.tube(mk.vadd(c, (0, -0.05, 0.22)), mk.vadd(c, (0, -0.058, 0.236)), 0.022, 14, "Mat_Rubber"),
                   mk.tube(mk.vadd(c, (0.055, 0, 0.02)), mk.vadd(c, (0.095, 0, 0.02)), 0.020, 16, "Mat_Alu"), mk.tube(mk.vadd(c, (-0.055, 0, 0.02)), mk.vadd(c, (-0.085, 0, 0.02)), 0.014, 16, "Mat_Alu"),
                   mk.obox(mk.vadd(c, (0, -0.03, -0.01)), (c[0], -0.84, NOSE_FLOOR + 0.02), 0.035, 0.014, "Mat_Steel_Dark")])
    sight.smooth_angle = 40.0
    inside_static("Bombsight", sight, True)
    drums = []
    for i, (s, z) in enumerate(((1.02, 0.36), (1.42, 0.40))):  # spare magazines on the starboard glazing [item 7]
        q = B.fus_x_at(s, z) - 0.115
        drums.append(_drum((q, -s, z - 0.05), mk.vnorm((-1.0, 0.0, 0.45))))
    for i in range(2):
        drums.append(_drum((-0.19, -1.36 - 0.31 * i, NOSE_FLOOR + 0.035), (0, 0, 1)))
    inside_static("Magazines_Nose", merge(drums), True)
    # instruments and bomb gear on the port side, spare throttle levers to starboard [item 8]
    q = hw(1.00, 1.45, -0.32, -0.08, 0.035)
    panel = [mk.box((-q, -1.22, -0.20), (0.010, 0.42, 0.20), "Mat_Panel")]
    for i, k in enumerate(("asi", "alt", "clock")):
        panel += [mk.tube((-q + 0.005, -1.08 - 0.115 * i, -0.17), (-q + 0.010, -1.08 - 0.115 * i, -0.17), 0.044, 24, "Mat_Black"),
                  mk.disc((-q + 0.0106, -1.08 - 0.115 * i, -0.17), (1, 0, 0), 0.039, 28, "Mat_Dials", G.MUST["uv_dials"][k])]
    panel += [mk.tube((-q + 0.004, -1.06 - 0.040 * i, -0.262), (-q + 0.020, -1.06 - 0.040 * i, -0.268), 0.0035, 6, "Mat_Steel") for i in range(8)]
    inside_static("Commander_Panel", merge(panel), True)
    w = hw(1.50, 1.80, -0.25, 0.02, 0.05)
    o = (w - 0.02, -1.66, -0.16)
    inside_static("Throttle_Quadrant_Nose", merge([mk.plate([(-0.07, -0.06), (0.07, -0.06), (0.07, 0.02), (0.03, 0.05), (-0.03, 0.05), (-0.07, 0.02)], 0.050, "Mat_Interior", origin=o, u=(0, 1, 0), v=(0, 0, 1))]), True)
    for i, dx in ((1, -0.014), (2, 0.010)):
        C._lever(f"Ctl_Throttle_Nose_{i}", (o[0] + dx, o[1], o[2]), 0.15, 22.0, "Mat_Black", 0.0, 44.0, "throttle", "lever_aft_opens", 0.013)
    p = (-0.36, -1.62, NOSE_FLOOR)
    C._lever("Ctl_Bomb_Doors", p, 0.26, -12.0, "Mat_Lamp_Red", 0.0, 35.0, "bomb_doors", "lever_aft_opens", 0.016)
    C._lever("Ctl_Bomb_Release", (p[0] + 0.05, p[1], p[2]), 0.22, -12.0, "Mat_Black", 0.0, 35.0, "bomb_release", "lever_aft_releases", 0.014)
    board = [mk.box((0.24, -1.06, -0.20), (0.24, 0.30, 0.010), "Mat_Wood"), mk.box((0.24, -1.06, -0.194), (0.20, 0.25, 0.002), "Mat_Paper"), mk.tube((0.32, -1.06, -0.20), (0.33, -1.06, NOSE_FLOOR), 0.010, 8, "Mat_Steel_Dark")]
    inside_static("Map_Board", merge(board), True)
    G.MUST["eye_nose"] = (0.02, -1.10, 0.18)


def _bomb(c, length=1.62, r=0.105):
    """110 kg bomb: ogive body with a cone and four fins in a ring; c = middle of it, nose forwards [the 110 kg wz. 31's
    outline is drawn from the plan's bomb silhouettes, simplified]."""
    L = length
    n = (c[0], c[1] + L / 2, c[2])
    d = (0.0, -1.0, 0.0)
    prof = [(1e-4, 0.0), (0.022, 0.004), (0.045, 0.045), (0.075, 0.13), (0.096, 0.24), (r, 0.36), (r, 0.86), (0.096, 1.02), (0.070, 1.20), (0.044, 1.36), (0.036, L - 0.02), (1e-4, L)]
    m = [mk.lathe(prof, n, d, 20, "Mat_Bomb"), mk.lathe([(r + 0.001, 0.50), (r + 0.001, 0.525)], n, d, 20, "Mat_Prop_Tip")]
    for k in range(4):
        q = math.radians(45 + 90 * k)
        m.append(mk.plate([(0.036, L - 0.34), (0.055, L - 0.34), (r, L - 0.18), (r, L), (0.036, L)], 0.003, "Mat_Bomb", origin=n, u=(math.cos(q), 0, math.sin(q)), v=d))
    m.append(mk.lathe([(r, L - 0.10), (r + 0.002, L - 0.05), (r, L)], n, d, 20, "Mat_Bomb"))
    m[-1].f, m[-1].fm, m[-1].fuv = m[-1].f[:-2], m[-1].fm[:-2], m[-1].fuv[:-2]
    out = merge(m)
    out.smooth_angle = 35.0
    return out


def _bombs():
    """Sixteen bombs in the wing roots, two tiers of four cells a side, and four in the fuselage; they lie level."""
    yc = -(P.BOMB_S[0] + P.BOMB_S[1]) / 2 + 0.02
    wing, ribs = [], []
    for a, b in P.WING_CELLS:
        for z in (-0.405, -0.185):
            x = (a + b) / 2
            wing.append(_bomb((x, yc - 0.01, z)))
    s0, s1 = P.BOMB_S[0] - 0.03, P.BOMB_S[1] + 0.03

    def rib(x):
        ss = G.stations(s0, s1, 0.24)
        out = [(-s, G.wing_surface_z(x, s, True) - 0.012) for s in ss] + [(-s, G.wing_surface_z(x, s, False) + 0.012) for s in ss[::-1]]
        return mk.plate(out, 0.006, "Mat_Interior", origin=(x, 0, 0), u=(0, 1, 0), v=(0, 0, 1))
    xs = [P.WING_CELLS[0][0] - 0.015] + [(p[1] + q[0]) / 2 for p, q in zip(P.WING_CELLS, P.WING_CELLS[1:])] + [P.WING_CELLS[-1][1] + 0.015]
    ribs += [rib(x) for x in xs]
    for s in (s0, s1):
        top, bot = [], []
        for x in G.stations(xs[0], xs[-1], 0.3):
            top.append((x, G.wing_surface_z(x, s, True) - 0.012))
            bot.append((x, G.wing_surface_z(x, s, False) + 0.012))
        ribs.append(mk.plate(top + bot[::-1], 0.006, "Mat_Interior", origin=(0, -s, 0), u=(1, 0, 0), v=(0, 0, 1)))
    for a, b in P.WING_CELLS:  # hooks of the racks on the ribs [detail drawing of the racks]
        for z in (-0.405, -0.185):
            for dy in (-0.22, 0.22):
                ribs.append(mk.obox((a - 0.012, yc + dy, z + 0.05), ((a + b) / 2, yc + dy, z + 0.107), 0.040, 0.012, "Mat_Steel_Dark"))
    wm, rm = merge(wing), merge(ribs)
    wm.smooth_angle, rm.smooth_angle = 35.0, 25.0
    G.both(lambda side, sx: (G.static(f"Bombs_Wing_{side}", "Exterior", G.sided(wm, sx), lod=False), G.static(f"Bomb_Racks_Wing_{side}", "Exterior", G.sided(rm, sx), lod=False)))
    body = [_bomb((x, yc, z)) for x in (-0.150, 0.150) for z in (-0.690, -0.455)]
    b = merge(body)
    b.smooth_angle = 35.0
    inside_static("Bombs_Fuselage", b, True, lod=False)
    rack = [mk.box((0.0, yc + dy, -0.55), (0.030, 0.05, 0.56), "Mat_Interior") for dy in (-0.40, 0.0, 0.40)]
    rack += [mk.obox((0.0, yc + dy, z + 0.09), (sx * 0.150, yc + dy, z + 0.109), 0.04, 0.012, "Mat_Steel_Dark") for dy in (-0.22, 0.22) for z in (-0.690, -0.455) for sx in (-1, 1)]
    inside_static("Bomb_Racks_Fuselage", merge(rack), True, lod=False)
    G.MUST["bomb_count"] = 20
    G.MUST["bomb_doors"] = [*G.MUST["body_bomb_doors"], *G.MUST["wing_bomb_doors"]]


def _passage():
    floor("Floor_Passage", 3.56, BAY[1], DECK)
    floor("Floor_Radio", BAY[1] + 0.04, 6.95, DECK - 0.10)
    # boxing over the wing roots, which stand above the floor on both sides [assumed]
    end = G.wing_te(0.42)
    st = G.stations(3.56, end - 0.01, 0.12)
    sides = []
    for sx in (-1.0, 1.0):
        rows = []
        for s in st + [end + 0.03]:
            z = max(G.wing_surface_z(x, min(s, st[-1]), True) for x in (0.42, 0.48, 0.54, 0.60)) + 0.012
            z = max(z, DECK - 0.09)
            foot = B.fus_x_at(s, DECK - 0.11) - 0.012
            x = min(0.405, foot)
            rows.append([(sx * x, -s, DECK - 0.11), (sx * x, -s, z), (sx * (B.fus_x_at(s, z) - 0.010), -s, z)])
        rows.append([(sx * min(abs(x), foot), y, DECK - 0.11) for x, y, _ in rows[-1]])
        sides.append(mk.loft(rows, "Mat_Interior", closed=False))
    box = merge(sides)
    box.smooth_angle = 30.0
    inside_static("Wing_Root_Boxing", box, True)
    # container of the flares and the emergency hand pump [assumed]
    x = hw(4.0, 4.4, 0.0, 0.3, 0.04)
    box = merge([mk.box((x - 0.06, -4.2, 0.14), (0.12, 0.36, 0.28), "Mat_Olive")] + [mk.tube((-x + 0.06, -4.05 - 0.13 * i, -0.10), (-x + 0.06, -4.05 - 0.13 * i, 0.32), 0.05, 14, "Mat_Oxygen") for i in range(3)])
    inside_static("Passage_Equipment", box, True)


def _radio():
    """Radio operator and dorsal gunner: N1L/L set, bench he stands on, spare magazines [items 40 to 43]."""
    x = hw(5.70, 6.40, 0.20, 0.72, 0.035)
    fz = DECK - 0.10
    r = [mk.box((-x + 0.12, -6.05, 0.52), (0.24, 0.56, 0.34), "Mat_Radio"), mk.box((-x + 0.13, -6.05, 0.20), (0.26, 0.60, 0.022), "Mat_Wood"), mk.box((-x + 0.11, -6.05, 0.02), (0.20, 0.46, 0.26), "Mat_Radio"),
         mk.obox((-x + 0.24, -5.80, 0.19), (-x + 0.24, -5.80, fz), 0.025, 0.025, "Mat_Interior", up=(0, 1, 0)), mk.obox((-x + 0.24, -6.30, 0.19), (-x + 0.24, -6.30, fz), 0.025, 0.025, "Mat_Interior", up=(0, 1, 0)),
         mk.box((-x + 0.24, -6.22, 0.215), (0.07, 0.10, 0.012), "Mat_Black"), mk.sphere((-x + 0.26, -6.20, 0.235), 0.013, 8, 6, "Mat_Black")]
    for i in range(4):
        for z, q in ((0.60, 0.030), (0.45, 0.020)):
            r.append(mk.tube((-x + 0.24, -5.85 - 0.13 * i, z), (-x + 0.256, -5.85 - 0.13 * i, z), q if (i + int(z * 20)) % 2 else q * 0.7, 14, "Mat_Black"))
    r.append(mk.box((-x + 0.241, -6.05, 0.53), (0.003, 0.20, 0.05), "Mat_Alu"))
    inside_static("Radio_Set", merge(r), True)
    seat = merge([_cushion((0.02, -6.02, 0.02), 0.34, 0.34, 0.07), mk.tube((0.02, -6.02, -0.02), (0.02, -6.02, fz), 0.028, 12, "Mat_Steel_Dark")])
    inside_static("Seat_Radio", seat, True)
    w = min(hw(6.55, 7.25, -0.08, 0.0, 0.05), 0.40)
    bench = [mk.box((0.0, -6.92, -0.03), (2 * w, 0.62, 0.030), "Mat_Wood")] + [mk.obox((sx * (w - 0.04), -s, -0.05), (sx * (w - 0.04), -s, fz), 0.03, 0.03, "Mat_Interior", up=(0, 1, 0)) for sx in (-1, 1) for s in (6.66,)]
    inside_static("Bench_Gunner", merge(bench), True)
    y = hw(6.3, 7.4, 0.18, 0.45, 0.06)
    inside_static("Magazines_Dorsal", merge([_drum((y - 0.02, -6.52 - 0.31 * i, 0.32), (1, 0, 0)) for i in range(3)]), True)
    G.MUST["eye_dorsal"] = (0.0, -7.06, 0.94)


def _ventral():
    """Ventral gunner lies or kneels behind the opening; pads, magazines and the step beside it [items 44, 45]."""
    t0, t1 = P.TUB
    s0, s1 = 7.05, t0 + 0.06
    floor("Floor_Rear", s0, s1, REAR_FLOOR, half=0.40)
    pad = [mk.box((0.0, -(s0 + s1) / 2 - 0.15, REAR_FLOOR + 0.022), (0.34, 0.90, 0.045), "Mat_Leather")]
    inside_static("Pad_Ventral", merge(pad), True)
    drums = [_drum((sx * (B.fus_x_at(8.30, -0.30) - 0.055), -7.62 - 0.30 * i, -0.20), (1, 0, 0)) for i in range(3) for sx in ((1.0, -1.0) if i < 2 else (1.0,))]
    inside_static("Magazines_Ventral", merge(drums), True)
    G.MUST["eye_ventral"] = (0.0, -8.30, -0.30)


def build_cabin():
    _structure()
    _tanks()
    _nose()
    _bombs()
    _passage()
    _radio()
    _ventral()
    G.MUST["lamps"] = LAMPS
    G.MUST["equipment_nodes"] = list(EQUIP)
    G.MUST["crew"] = {"commander": (0.10, -1.45, 0.0), "pilot": (0.0, -3.15, 0.25), "radio_operator": (0.0, -6.45, 0.25), "ventral_gunner": (0.0, -7.85, -0.30)}
