"""Crew stations of the B-25J outside the flight deck (b25): bombardier, navigator, turret gunner, bomb bay,
radio operator and waist gunners, tail gunner; formers, bulkheads, floors, spars and fuel tanks.

Arrangement after the Pilot Training Manual, the cutaway drawing and photographs of other B-25Js; what has
no source is marked [assumed] here and in the README. Same frame as geom.py.
"""

import math

import cockpit as C
import geom as G
import geom_body as B
import plan_data as P
from cockpit import EQUIP, INSIDE, LAMPS, _cushion, inside_static
from lib import meshkit as mk
from lib.meshkit import lerp, merge

GAL = 3.785411784
TANKS_GAL = dict(front=184.0, rear=151.0, auxiliary=152.0)  # each side [manual]
NOSE_FLOOR, NAV_FLOOR, REAR_FLOOR = -0.45, -0.82, -0.76
BAY_ROOF = 0.60


def hw(s0, s1, z0, z1, margin):
    """Largest half width inside the skin over a range of stations and heights."""
    return min(B.fus_x_at(lerp(s0, s1, i / 8), lerp(z0, z1, j / 4)) for i in range(9) for j in range(5)) - margin


def floor(name, s0, s1, z, x0=None, x1=None, mat="Mat_Floor"):
    w = hw(s0, s1, z - 0.012, z, 0.02)
    x0, x1 = -w if x0 is None else max(x0, -w), w if x1 is None else min(x1, w)
    return inside_static(name, mk.box(((x0 + x1) / 2, -(s0 + s1) / 2, z - 0.006), (x1 - x0, s1 - s0, 0.012), mat))


def inset_ring(s, d):
    """The skin's section moved inwards by about d."""
    r = B.full_ring(s)
    w, zb, zt = B.cross_section(s)[:3]
    kx, kz, zc = (w - d) / w, (zt - zb - 2 * d) / (zt - zb), (zt + zb) / 2
    return [(p[0] * kx, p[1], zc + (p[2] - zc) * kz) for p in r]


def former(s, depth=0.045, keep=None):
    """Channel round the inside of the skin, open towards it; keep(x, z) leaves out windows, doors and hatches."""
    a, b = (inset_ring(s, d)[::2] for d in (0.012, 0.012 + depth))
    n = len(a)
    m = mk.Mesh("Mat_Interior")
    t = 0.010
    for dy in (-t, t):
        m.v += [(p[0], p[1] + dy, p[2]) for p in a] + [(p[0], p[1] + dy, p[2]) for p in b]
    for j in range(n):
        k = (j + 1) % n
        if keep and not (keep(a[j][0], a[j][2]) and keep(a[k][0], a[k][2])):
            continue
        m.face((j, k, n + k, n + j))
        m.face((2 * n + j, 3 * n + j, 3 * n + k, 2 * n + k))
        m.face((n + j, n + k, 3 * n + k, 3 * n + j))
    m.smooth_angle = 30.0
    return m


def bulkhead(s, z0, z1, openings=(), d=0.02):
    """Wall across the fuselage between two heights; openings = [(x0, z0, x1, z1)] with rounded corners."""
    zs = sorted({lerp(z0, z1, k / 12) for k in range(13)})
    r = [(min(B.fus_x_at(s, z) - d, 9), z) for z in zs]
    out = [(x, z) for x, z in r] + [(-x, z) for x, z in reversed(r)]
    m = mk.plate(out, 0.010, "Mat_Interior", origin=(0, -s, 0), u=(1, 0, 0), v=(0, 0, 1))
    m.fm = ["Mat_Interior"] * len(m.f)
    for x0, za, x1, zb in openings:
        G.cut(m, G.prism(G.rounded(x0, za, x1, zb, 0.07), "y"), "open")
        _, m = G.take(m, "open")
    m.smooth_angle = 30.0
    return m


def _structure():
    clear = {"R": (P.WAIST["R"], P.WAIST_Z), "L": (P.WAIST["L"], P.WAIST_Z)}

    def keep(s):
        def ok(x, z):
            for side, ((a, b), (z0, z1)) in clear.items():
                if a - 0.03 < s < b + 0.03 and (x > 0) == (side == "R") and z0 - 0.02 < z < z1 + 0.02 and abs(x) > 0.3:
                    return False
            if 4.38 < s < 5.42 and z > 0.9:
                return False  # turret ring
            if 5.12 < s < 7.6 and z < -0.60:
                return False  # bomb doors
            if s < 3.85 and z > 0.60:
                return False  # flight deck glazing
            if (P.HATCH_FWD[0] - 0.03 < s < P.HATCH_FWD[1] + 0.03 or P.HATCH_AFT[0] - 0.03 < s < P.HATCH_AFT[1] + 0.03) and z < -0.4 and abs(x) < 0.36:
                return False
            if s < 3.2 and z < -0.5 and -0.22 < x < 0.28:
                return False  # nose wheel door
            return True
        return ok
    st = [0.80, 1.10, 1.95, 2.30, 2.70, 3.10, 3.54, 3.92, 4.36, 4.75, 5.08, 5.45, 5.85, 6.25, 6.65, 7.05, 7.62, 8.02, 8.42, 8.72, 9.05, 9.57, 10.0, 10.38,
          10.75, 11.10, 11.47, 11.85, 12.25, 12.65, 13.05, 13.5, 13.9, 14.3, 14.6]
    rings = []
    for s in st:
        k = keep(s)
        if s < 1.9:
            k = lambda x, z: z < -0.02
        rings.append(former(s, 0.035 if s < 12 else 0.028, k))
    inside_static("Fuselage_Formers", merge(rings), lod=False)
    # stringers along the rear fuselage and the bomb bay
    lines = []
    for z in (-0.55, -0.22, 0.10, 0.78, 0.98):
        for sx in (-1.0, 1.0):
            pts = []
            for s in G.stations(7.65, 14.5, 0.7):
                zz = lerp(z, 0.35 + (z - 0.35) * 0.45, (s - 7.65) / 6.85)
                pts.append((sx * (B.fus_x_at(s, zz) - 0.022), -s, zz))
            lines.append(mk.polytube(pts, 0.009, 4, "Mat_Interior"))
    inside_static("Stringers", merge(lines), lod=False)
    walls = [bulkhead(1.92, -0.80, 0.60, [(-0.60, -0.78, -0.24, -0.10)]), bulkhead(3.80, -0.84, 0.90, [(-0.60, -0.80, -0.24, -0.10), (-0.28, 0.02, 0.28, 0.88)]),
             bulkhead(5.09, -0.86, 1.14, [(-0.36, BAY_ROOF + 0.03, 0.36, 1.10)]), bulkhead(7.63, -0.86, 1.12, [(-0.36, BAY_ROOF + 0.03, 0.36, 1.08)]),
             bulkhead(11.30, -0.62, 0.98, [(-0.28, -0.42, 0.28, 0.78)])]
    inside_static("Bulkheads", merge(walls), True)
    # wing carried through the bay under the roof
    spars = []
    for s in (5.47, 7.46):
        w = hw(s - 0.05, s + 0.05, 0.30, 0.56, 0.02)
        spars += [mk.box((0, -s, 0.56), (2 * w, 0.09, 0.03), "Mat_Interior"), mk.box((0, -s, 0.32), (2 * w, 0.09, 0.03), "Mat_Interior"), mk.box((0, -s, 0.44), (2 * w, 0.012, 0.24), "Mat_Interior")]
    inside_static("Wing_Carry_Through", merge(spars), True)


def _tanks():
    """Self-sealing cells between the spars; the shape follows the wing, the contents are the manual's."""
    def cell(x0, x1, s0, s1, d=0.035):
        rings = []
        for x in (x0, (x0 + x1) / 2, x1):
            up = [(x, -s, G.wing_surface_z(x, s, True) - d) for s in G.stations(s0, s1, 0.3)]
            lo = [(x, -s, G.wing_surface_z(x, s, False) + d) for s in G.stations(s0, s1, 0.3)]
            rings.append(up + lo[::-1])
        m = mk.loft(rings, "Mat_Rubber", cap_start=True, cap_end=True)
        m.smooth_angle = 30.0
        return m
    cells = {"Front": cell(0.80, 2.10, 5.55, 6.40), "Rear": cell(0.80, 2.10, 6.44, 7.32), "Aux": cell(3.72, 5.10, 5.72, 7.00)}
    names = []
    for key, m in cells.items():
        def make(side, sx, key=key, m=m):
            G.static(f"Fuel_Tank_{key}_{side}", "Exterior", G.sided(m, sx), lod=False)
            names.append(f"Fuel_Tank_{key}_{side}")
        G.both(make)
    G.MUST["fuel_tank_nodes"] = names
    G.MUST["tank_litres"] = {f"{k}_each": g * GAL for k, g in TANKS_GAL.items()}


def _lamp(name, p, colour, meaning):
    G.static(name, "Cockpit", mk.sphere(p, 0.008, 10, 6, f"Mat_Lamp_{colour}"), lod=False)
    LAMPS.append({"node": name, "colour": colour.lower(), "meaning": meaning})


def _bombardier():
    floor("Floor_Bombardier", 0.72, 1.60, NOSE_FLOOR)
    seat = [_cushion((-0.10, -1.35, -0.20), 0.38, 0.34, 0.08), mk.box((-0.10, -1.35, -0.33), (0.32, 0.28, 0.20), "Mat_Interior"),
            mk.box((-0.10, -1.545, 0.03), (0.36, 0.03, 0.34), "Mat_Quilt")]
    inside_static("Seat_Bombardier", merge(seat), True)
    c = (0.0, -0.56, -0.26)  # Norden sight on its stabiliser [manual; drawn as a simplified outline]
    sight = merge([mk.box((c[0], c[1] - 0.06, c[2] - 0.12), (0.26, 0.30, 0.10), "Mat_Black"), mk.tube((c[0], c[1], c[2] - 0.07), (c[0], c[1], c[2] + 0.05), 0.085, 20, "Mat_Black"),
                   mk.sphere((c[0], c[1], c[2] + 0.06), 0.085, 18, 10, "Mat_Black", (1, 1, 0.75)), mk.tube((c[0], c[1] - 0.05, c[2] + 0.09), (c[0], c[1] - 0.15, c[2] + 0.20), 0.022, 12, "Mat_Black"),
                   mk.tube((c[0], c[1] - 0.15, c[2] + 0.20), (c[0], c[1] - 0.17, c[2] + 0.222), 0.028, 12, "Mat_Rubber"), mk.tube((c[0], c[1], c[2] - 0.17), (c[0], c[1], c[2] - 0.25), 0.05, 14, "Mat_Steel_Dark"),
                   *[mk.tube((c[0] + 0.13, c[1] - 0.12 + 0.07 * i, c[2] - 0.10), (c[0] + 0.165, c[1] - 0.12 + 0.07 * i, c[2] - 0.10), 0.022, 14, "Mat_Alu") for i in range(3)]])
    sight.smooth_angle = 40.0
    inside_static("Bombsight", sight, True)
    # panel on the port side with airspeed, altitude and air temperature, bomb switches below
    panel = merge([mk.box((-0.41, -0.99, -0.13), (0.012, 0.36, 0.18), "Mat_Black")]
                  + [mk.tube((-0.403, -0.88 - 0.10 * i, -0.10), (-0.398, -0.88 - 0.10 * i, -0.10), 0.036, 20, "Mat_Steel_Dark") for i in range(3)]
                  + [mk.disc((-0.3975, -0.88 - 0.10 * i, -0.10), (1, 0, 0), 0.032, 24, "Mat_Dials", G.MUST["uv_dials"][k]) for i, k in enumerate(("asi", "alt", "oat"))]
                  + [mk.tube((-0.404, -0.85 - 0.035 * i, -0.18), (-0.385, -0.85 - 0.035 * i, -0.186), 0.004, 6, "Mat_Steel") for i in range(8)])
    inside_static("Bombardier_Panel", panel, True)
    o = (0.36, -1.12, -0.40)
    G.pivot("Ctl_Bomb_Doors", "Cockpit", o, merge([mk.tube(o, mk.vadd(o, (0, 0, 0.20)), 0.007, 8, "Mat_Steel"), mk.sphere(mk.vadd(o, (0, 0, 0.21)), 0.017, 10, 8, "Mat_Lamp_Red")]),
            lod=False, extras=G.control("X", 0.0, 35.0, "bomb_doors", "lever_aft_opens"))
    o = (0.40, -1.12, -0.40)
    G.pivot("Ctl_Bomb_Release", "Cockpit", o, merge([mk.tube(o, mk.vadd(o, (0, 0, 0.17)), 0.007, 8, "Mat_Steel"), mk.sphere(mk.vadd(o, (0, 0, 0.18)), 0.015, 10, 8, "Mat_Black")]),
            lod=False, extras=G.control("X", 0.0, 35.0, "bomb_release", "lever_aft_releases"))
    # ammunition boxes along the windows with their straps, the belts to the guns [photo B25k]
    parts = []
    for sx in (-1.0, 1.0):
        for i, s in enumerate((0.95, 1.27)):
            x = sx * (min(B.fus_x_at(s - 0.14, z) for z in (-0.02, 0.10)) - 0.065)
            parts += [mk.box((x, -s, 0.055), (0.085, 0.29, 0.17), "Mat_Olive"), mk.box((x, -s, 0.055), (0.089, 0.03, 0.174), "Mat_Webbing")]
    inside_static("Ammunition_Nose", merge(parts), True)

    def belt(pts, n=26):
        rounds = []
        path = C._smooth(pts, 8)
        for k in range(n):
            t = k / (n - 1) * (len(path) - 1)
            i = min(int(t), len(path) - 2)
            p = mk.vlerp(path[i], path[i + 1], t - i)
            rounds.append(mk.tube(mk.vadd(p, (-0.045, 0, 0)), mk.vadd(p, (0.03, 0, 0)), 0.0085, 6, "Mat_Brass", 0.0085))
            rounds.append(mk.tube(mk.vadd(p, (0.03, 0, 0)), mk.vadd(p, (0.055, 0, 0)), 0.006, 6, "Mat_Copper", 0.002))
        return rounds
    b = belt([(0.33, -0.86, 0.15), (0.24, -0.80, 0.27), (0.14, -0.70, 0.24), (0.07, -0.55, 0.13)]) + belt([(0.33, -1.10, 0.10), (0.30, -0.98, 0.12), (0.25, -0.85, 0.02), (0.21, -0.72, -0.05)], 18)
    G.static("Ammunition_Belts_Nose", "Cockpit", merge(b), lod=False)
    quilt = []
    for sx in (-1.0, 1.0):  # quilted lining behind the glazing [photo]
        quilt.append(mk.sheet(lambda i, j, sx=sx: (sx * (B.fus_x_at(lerp(1.62, 1.90, i), lerp(-0.60, 0.05, j)) - 0.03), -lerp(1.62, 1.90, i), lerp(-0.60, 0.05, j)), 4, 8, "Mat_Quilt"))
    inside_static("Lining_Nose", merge(quilt), lod=False)
    G.MUST["eye_bombardier"] = (-0.06, -1.22, 0.30)


def _navigator():
    floor("Floor_Navigator_Fwd", 3.30, P.HATCH_FWD[0] - 0.02, NAV_FLOOR)
    floor("Floor_Navigator_Aft", P.HATCH_FWD[1] + 0.02, 5.07, NAV_FLOOR)
    floor("Floor_Crawlway", 1.95, 3.30, -0.80, -0.68, -0.21)
    x = hw(3.95, 4.6, -0.15, 0.1, 0.03)
    table = merge([mk.box((-x + 0.17, -4.12, -0.03), (0.34, 0.52, 0.018), "Mat_Wood"), mk.tube((-x + 0.30, -3.90, -0.04), (-x + 0.30, -3.90, NAV_FLOOR), 0.012, 8, "Mat_Steel"),
                   mk.quad((-x + 0.05, -4.32, -0.019), (-x + 0.30, -4.32, -0.019), (-x + 0.30, -3.94, -0.019), (-x + 0.05, -3.94, -0.019), "Mat_Paper"),
                   mk.polytube([(-x + 0.06, -4.38, -0.02), (-x + 0.05, -4.40, 0.22), (-x + 0.14, -4.30, 0.28)], 0.006, 6, "Mat_Black"), mk.tube((-x + 0.14, -4.30, 0.29), (-x + 0.17, -4.28, 0.25), 0.012, 10, "Mat_Black", 0.03)])
    inside_static("Navigator_Table", table, True)
    seat = merge([_cushion((-0.10, -4.35, -0.36), 0.34, 0.34, 0.07), mk.tube((-0.10, -4.35, -0.39), (-0.10, -4.35, -0.62), 0.03, 12, "Mat_Steel_Dark"),
                  mk.obox((-0.10, -4.35, -0.62), (-0.52, -4.35, -0.66), 0.05, 0.04, "Mat_Steel_Dark")])
    inside_static("Seat_Navigator", seat, True)
    # shelf with radio, frequency meter and drift meter to starboard [assumed arrangement]
    r = hw(3.90, 4.6, -0.2, 0.55, 0.03)
    shelf = [mk.box((r - 0.10, -4.20, 0.34), (0.20, 0.52, 0.24), "Mat_Radio"), mk.box((r - 0.10, -4.20, 0.03), (0.20, 0.48, 0.28), "Mat_Radio"), mk.box((r - 0.12, -4.20, -0.13), (0.24, 0.60, 0.018), "Mat_Interior"),
             mk.tube((r - 0.22, -4.72, -0.35), (r - 0.22, -4.72, NAV_FLOOR + 0.02), 0.055, 16, "Mat_Black"), mk.tube((r - 0.22, -4.72, -0.35), (r - 0.26, -4.72, -0.22), 0.028, 12, "Mat_Black")]
    for i in range(4):
        for z in (0.40, 0.28, 0.08, -0.02):
            shelf.append(mk.tube((r - 0.20, -4.03 - 0.11 * i, z), (r - 0.216, -4.03 - 0.11 * i, z), 0.016 if i % 2 else 0.024, 12, "Mat_Black"))
    inside_static("Navigator_Equipment", merge(shelf), True)
    bottles = merge([mk.tube((-0.52 + 0.17 * i, -5.0, NAV_FLOOR + 0.02), (-0.52 + 0.17 * i, -5.0, -0.28), 0.07, 14, "Mat_Oxygen") for i in range(3)])
    inside_static("Oxygen_Bottles", bottles, True)


def _bomb(nose, d=(0.0, -1.0, 0.0), length=1.36, r=0.178):
    """500 lb general purpose bomb: ogive body, cone and box fin; 14 in across."""
    L = length
    prof = [(0.022, -0.02), (0.022, 0.0), (0.055, 0.0), (0.10 * 1.0, 0.045), (0.142, 0.115), (0.168, 0.20), (r, 0.30), (r, 0.68), (0.165, 0.78), (0.13, 0.90), (0.085, 1.02), (0.06, 1.08), (0.055, L - 0.04)]
    m = [mk.lathe(prof, nose, d, 24, "Mat_Bomb")]
    for t in (0.36, 0.72):
        m.append(mk.lathe([(r + 0.001, t), (r + 0.001, t + 0.022)], nose, d, 24, "Mat_Prop_Tip"))
    a = r * 0.92
    c = lambda x, z, t: mk.vadd(mk.vadd(nose, mk.vmul(d, t)), (x, 0, z))
    for x0, z0, x1, z1 in ((-a, -a, a, -a), (a, -a, a, a), (a, a, -a, a), (-a, a, -a, -a)):
        m.append(mk.plate([(0, 0), (1, 0), (1, 1), (0, 1)], 0.004, "Mat_Bomb", origin=c(x0, z0, L - 0.20), u=mk.vsub(c(x1, z1, 0), c(x0, z0, 0)), v=mk.vmul(d, 0.20)))
    for k in range(4):
        q = math.radians(45 + 90 * k)
        m.append(mk.plate([(0.05, L - 0.36), (0.09, L - 0.36), (a * 1.40, L - 0.20), (a * 1.40, L), (0.05, L)], 0.004, "Mat_Bomb", origin=nose, u=(math.cos(q), 0, math.sin(q)), v=d))
    out = merge(m)
    out.smooth_angle = 35.0
    return out


def _bomb_bay():
    a, b = P.BOMB_BAY
    floor("Bomb_Bay_Roof", a, b, BAY_ROOF + 0.012, mat="Mat_Interior")  # the crawlway to the rear lies on it
    bombs, racks = [], []
    for sx in (-1.0, 1.0):
        for z in (-0.40, 0.06):  # four 500 lb bombs; the reference load is 2,100 lb of bombs [article]
            bombs.append(_bomb((sx * 0.29, -(a + 0.42), z)))
        for s in (a + 0.62, a + 1.45):
            racks.append(mk.box((sx * 0.52, -s, -0.10), (0.045, 0.06, 1.05), "Mat_Interior"))
            for z in (-0.40, 0.06):
                racks.append(mk.obox((sx * 0.50, -s, z + 0.17), (sx * 0.29, -s, z + 0.195), 0.05, 0.035, "Mat_Steel_Dark"))
        racks.append(mk.obox((sx * 0.52, -(a + 0.55), 0.44), (sx * 0.52, -(a + 1.52), 0.44), 0.05, 0.05, "Mat_Interior"))
        # control cables and pipes along the walls [photo]
        x = sx * (hw(a, b, -0.1, 0.3, 0.05))
        for i, z in enumerate((-0.02, 0.05, 0.12, 0.24)):
            racks.append(mk.tube((x, -a - 0.02, z), (x, -b + 0.02, z), 0.005 if i < 3 else 0.017, 6, "Mat_Steel" if i < 3 else "Mat_Interior", caps=False))
    m = merge(bombs)
    m.smooth_angle = 35.0
    inside_static("Bombs", m, True)
    r = merge(racks)
    r.smooth_angle = 30.0
    inside_static("Bomb_Racks", r, True)
    G.MUST["bomb_count"] = 4


def _rear():
    """Radio operator, waist guns with their boxes, the hatch, chemical closet left out."""
    floor("Floor_Rear_Fwd", 7.66, P.HATCH_AFT[0] - 0.02, REAR_FLOOR)
    x = hw(7.75, 8.6, -0.1, 0.6, 0.03)
    desk = [mk.box((x - 0.17, -8.12, -0.12), (0.34, 0.68, 0.018), "Mat_Wood"), mk.box((x - 0.13, -7.98, 0.06), (0.26, 0.34, 0.30), "Mat_Radio"), mk.box((x - 0.13, -8.32, 0.03), (0.26, 0.28, 0.24), "Mat_Radio"),
            mk.box((x - 0.13, -8.10, 0.37), (0.26, 0.58, 0.26), "Mat_Radio"), mk.box((x - 0.30, -8.40, -0.10), (0.06, 0.09, 0.02), "Mat_Black"), mk.sphere((x - 0.31, -8.38, -0.075), 0.013, 8, 6, "Mat_Black")]
    for i in range(5):
        for z in (0.44, 0.31, 0.12, 0.00):
            desk.append(mk.tube((x - 0.26, -7.87 - 0.11 * i, z), (x - 0.277, -7.87 - 0.11 * i, z), 0.022 if (i + int(z * 10)) % 2 else 0.013, 12, "Mat_Black"))
    for z in (0.375,):
        desk.append(mk.box((x - 0.262, -8.10, z), (0.004, 0.22, 0.05), "Mat_Alu"))
    inside_static("Radio_Station", merge(desk), True)
    seat = merge([_cushion((0.12, -8.15, -0.34), 0.34, 0.34, 0.07), mk.tube((0.12, -8.15, -0.38), (0.12, -8.15, REAR_FLOOR), 0.030, 12, "Mat_Steel_Dark"),
                  mk.box((-0.07, -8.15, -0.12), (0.03, 0.32, 0.34), "Mat_Cushion")])
    inside_static("Seat_Radio", seat, True)
    boxes = []
    for side, sx in (("R", 1.0), ("L", -1.0)):
        s0, s1 = P.WAIST[side]
        w = hw(s0, s1, -0.74, -0.15, 0.03)
        boxes += [mk.box((sx * (w - 0.07), -(s0 + s1) / 2, -0.30), (0.14, 0.50, 0.26), "Mat_Olive"), mk.box((sx * (w - 0.07), -(s0 + s1) / 2, -0.30), (0.145, 0.035, 0.265), "Mat_Webbing")]
        boxes += [mk.box((sx * (w - 0.02), -(s0 + s1) / 2, -0.60), (0.012, 0.74, 0.28), "Mat_Quilt")]
    inside_static("Waist_Ammunition", merge(boxes), True)
    for z, nm in ((0.35, "Rear"),):
        inside_static(f"Oxygen_Bottles_{nm}", merge([mk.tube((-0.60, -7.80 - 0.18 * i, z - 0.55), (-0.60, -7.80 - 0.18 * i, z), 0.07, 14, "Mat_Oxygen") for i in range(3)]), True)
    G.MUST["eye_waist"] = (0.18, -9.12, 0.42)
    # catwalk to the tail, ammunition tracks beside it
    walk = [mk.obox((0.0, -11.10, B.fus_zb(11.10) + 0.10), (0.0, -14.70, B.fus_zb(14.70) + 0.10), 0.36, 0.012, "Mat_Floor")]
    for sx in (-1.0, 1.0):
        pts = [(sx * min(0.33, B.fus_x_at(s, 0.18) - 0.09), -s, lerp(-0.02, 0.30, (s - 11.5) / 3.6)) for s in G.stations(11.5, 15.1, 0.45)]
        walk += [mk.obox(p, q, 0.085, 0.10, "Mat_Alu") for p, q in zip(pts, pts[1:])]
    inside_static("Tail_Passage", merge(walk), True)


def _tail():
    s, z = 15.22, 0.34
    seat = merge([_cushion((0.0, -s, z), 0.30, 0.30, 0.09), mk.lathe([(0.14, z - 0.05), (0.05, z - 0.17), (0.04, z - 0.18)], (0, -s, 0), (0, 0, 1), 16, "Mat_Interior")])
    inside_static("Seat_Tail", seat, True)
    c = (0.0, -15.60, 0.68)  # control column with two grips, sight above it [photo]
    sight = merge([mk.box((c[0], c[1], c[2] - 0.10), (0.11, 0.10, 0.18), "Mat_Black"), mk.tube((0, c[1] + 0.02, c[2]), (0, c[1] + 0.02, c[2] + 0.12), 0.022, 12, "Mat_Steel_Dark"),
                   mk.box((0, c[1] - 0.02, c[2] + 0.17), (0.07, 0.10, 0.07), "Mat_Black"), mk.quad((-0.035, c[1] - 0.05, c[2] + 0.205), (0.035, c[1] - 0.05, c[2] + 0.205), (0.035, c[1] - 0.09, c[2] + 0.27), (-0.035, c[1] - 0.09, c[2] + 0.27), "Mat_Glass")]
                  + [mk.polytube([(0, c[1] + 0.02, c[2] + 0.09), (sx * 0.07, c[1] + 0.05, c[2] + 0.10), (sx * 0.10, c[1] + 0.06, c[2] + 0.02)], 0.013, 10, "Mat_Black") for sx in (-1, 1)])
    G.static("Tail_Gun_Controls", "Cockpit", sight, lod=False)
    EQUIP.append("Tail_Gun_Controls")
    armour = mk.plate([(-0.24, 0.40), (0.24, 0.40), (0.24, 0.72), (0.14, 0.80), (-0.14, 0.80), (-0.24, 0.72)], 0.010, "Mat_Interior", origin=(0, -15.76, 0), u=(1, 0, 0), v=(0, 0, 1))
    G.static("Tail_Armour", "Cockpit", armour, lod=False)


def build_cabin():
    _structure()
    _tanks()
    _bombardier()
    _navigator()
    _bomb_bay()
    _rear()
    _tail()
    _lamp("Lamp_Bomb_Doors", (-0.396, -1.13, -0.07), "Red", "bomb doors open")
    G.MUST["lamps"] = LAMPS
    G.MUST["equipment_nodes"] = list(EQUIP)
    G.MUST["crew_cg"] = (0.0, -5.60, 0.25)  # six men at their stations: 1.3, 3.2, 3.2, 4.9, 8.1 and 15.2 m [plan]
    assert INSIDE
