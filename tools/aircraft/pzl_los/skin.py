"""The skin of pzl_los: where every outer surface lies in the atlas, and what is painted there.

Each region is a flat projection of a surface, so frames, stringers, sheet joints and rivets are drawn in metres at their
place on the aircraft (lib/skinkit.py). Port and starboard share a region. Everything is in the authoring datum frame of
geom.py (s = -y, metres aft of the tip of the nose).

Khaki above and light blue-grey below with a low line between them [photos, colour profiles]; the tones are chosen by eye.
From the plan: joints of the fuselage and the wing, spars, ribs of the control surfaces. Assumed (README "Surface"): pitch
of the rivets, frames and stringers between the joints, wear, oil and soot.
"""

import numpy as np

import geom as G
import plan_data as P
from lib.skinkit import OIL, SOOT, Atlas, Paint, along, band, noise, preview, smooth

KHAKI = np.array((0.310, 0.268, 0.182))
LIGHT = np.array((0.625, 0.700, 0.730))
BARE = np.array((0.60, 0.60, 0.58))
RIVET_M = 0.040
FUS_JOINTS = (P.NOSE_FRAMES[3], P.st(3.55), P.st(5.95), P.st(6.78), P.st(7.66), P.st(9.61), P.st(11.10))
FUS_FRAMES = 0.41  # [assumed]
FUS_LINES = (0.47, 0.20, -0.12, -0.48)
WING_JOINTS = (P.JOINT_X, P.st(5.70), P.TIP_JOINT_X)
WING_SPARS = (0.15, 0.36, 0.62)  # front and rear walls of the corrugated box, false spar
RIB_PITCH = 0.36  # [assumed]
DEMARCATION = [(0.0, -0.10), (P.st(1.9), -0.30), (P.st(3.4), -0.46), (P.st(6.5), -0.46), (P.st(8.0), -0.36), (P.st(10.0), -0.22), (P.st(11.6), -0.08), (P.st(13.24), 0.0)]

A = Atlas(2048, {
    "wing_top": (1.0, 1.0, 0.50, 9.02, -8.66, -3.02),
    "wing_bottom": (0.8, 0.8, 0.50, 9.02, -8.66, -3.02),
    "fus_fore": (1.0, 1.0, 0.00, 5.95, -0.95, 1.22),
    "fus_aft": (1.0, 1.0, 5.90, 12.98, -0.95, 1.22),
    "fus_top": (0.8, 0.8, 0.00, 12.98, 0.0, 0.60),
    "fus_belly": (0.8, 0.8, 0.00, 12.98, 0.0, 0.60),
    "nac_side": (1.0, 1.0, 1.90, 6.30, -1.30, 0.40),
    "nac_top": (0.8, 0.8, 1.90, 6.30, -0.86, 0.86),
    "nac_belly": (0.8, 0.8, 1.90, 6.30, -0.86, 0.86),
    "tail_top": (0.8, 0.8, -0.02, 3.02, -13.00, -10.60),
    "tail_bottom": (0.6, 0.6, -0.02, 3.02, -13.00, -10.60),
    "fin_out": (1.0, 1.0, 11.15, 12.95, -0.30, 1.66),
    "fin_in": (0.7, 0.7, 11.15, 12.95, -0.30, 1.66),
    "plain": (0.3, 0.3, 0.0, 1.0, 0.0, 1.0),
})

SKIN_MATERIALS = ("Mat_Skin",)


def project(node, material, normal, centre):
    """The region a face lies in and the map from a datum point to its UV.

    `normal`, `centre`: of the face, datum frame. Whole faces go to one region, so none is torn."""
    n = node
    wing = n.startswith(("Wing_", "Aileron_", "Flap_", "Trim_Aileron_", "Slat_", "Oil_Cooler_"))
    if wing or (n.startswith("Bomb_Door_") and "_0" not in n):
        if n.startswith("Slat_"):
            up = normal[2] > -0.35
        elif n.startswith(("Flap_", "Bomb_Door_", "Oil_Cooler_")):
            up = False
        else:
            up = centre[2] >= G.chord_line_z(centre[0], -centre[1])
        r = A["wing_top" if up else "wing_bottom"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_H", "Elevator_", "Trim_Elevator_", "Tab_Elevator_")):
        r = A["tail_top" if centre[2] >= P.STAB_Z else "tail_bottom"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_V", "Rudder_", "Trim_Rudder_")):
        r = A["fin_out" if abs(centre[0]) > P.FIN_X else "fin_in"]
        return lambda p: r.uv(-p[1], p[2])
    if n.startswith(("Fuselage", "Bomb_Door_", "Tub_", "Canopy", "Glazing", "Aerial_")):
        if abs(normal[2]) > 0.75:
            r = A["fus_top" if normal[2] > 0 else "fus_belly"]
            return lambda p: r.uv(-p[1], abs(p[0]))
        r = A["fus_fore" if -centre[1] < 5.925 else "fus_aft"]
        return lambda p: r.uv(-p[1], p[2])
    if n.startswith(("Nacelle_", "Gear_Door_", "Cowl_", "Carb_", "Exhaust_")):
        if abs(normal[2]) > 0.75:
            r = A["nac_top" if normal[2] > 0 else "nac_belly"]
            return lambda p: r.uv(-p[1], abs(p[0]) - P.NAC_X)
        r = A["nac_side"]
        return lambda p: r.uv(-p[1], p[2])
    c = A["plain"].uv(0.5, 0.5)
    return lambda p: c


def _coat(part, colour, seed):
    a, b = A[part].grid()
    p = Paint(colour, 0.62, 0.0, a, b, seed)
    p.sheet(0.025, waves=0.0006)
    p.shade(0.05 * noise(a, b, 1.1, 1.1, seed + 4, 4))  # sun and rain
    p.rough += 0.05 * noise(a, b, 0.7, 0.05, seed + 5, 3)
    return p


def _panels(p, x, edges, y, cuts, seed, amount=0.022):
    """Every sheet between joints has its own slight tone."""
    rng = np.random.default_rng(seed)
    i, j = np.searchsorted(np.array(edges), x), np.searchsorted(np.array(cuts), y)
    p.shade(amount * rng.uniform(-1, 1, (len(edges) + 1, len(cuts) + 1))[i, j])


def _wear(p, d, amount, seed):
    """Paint rubbed off to the metal near the line d = 0."""
    k = smooth(0.30, 0.62, noise(p.a, p.b, 0.05, 0.05, seed, 3)) * np.exp(-(np.clip(d, 0, None) / 0.05) ** 2)
    p.mix(BARE, amount * k, 0.45, 0.6)


def _wing(top):
    part = "wing_top" if top else "wing_bottom"
    p = _coat(part, KHAKI if top else LIGHT, 30 if top else 40)
    a, s = p.a, -p.b
    le, te = along(a, G.wing_le), along(a, G.wing_te)
    chord = np.maximum(te - le, 0.1)
    c = (s - le) / chord
    hinge = along(a, lambda x: G.aileron_hinge_s(x) if P.AILERON_X[0] < x < P.AILERON_X[1] else 99.0)
    moving = s > hinge
    on = smooth(0.0, 0.01, s - le) * smooth(0.0, 0.01, te - s) * ~moving
    if not top:  # the khaki of the upper side comes round the leading edge
        edge = 0.028 + 0.006 * noise(a, s, 0.35, 0.35, 47)
        p.mix(KHAKI, smooth(edge + 0.016, edge - 0.012, s - le))
    _panels(p, a, [2.0, *WING_JOINTS], c, WING_SPARS, p.seed + 11)
    for x in np.arange(0.80, 8.7, RIB_PITCH):
        p.rivets(a - x, s, RIVET_M, on)
        t = np.clip((a - x) / RIB_PITCH, 0, 1)
        p.h -= 0.0006 * 4 * t * (1 - t) * on
    for f in WING_SPARS:
        for d in (-0.018, 0.018):
            p.rivets((c - f) * chord + d, a, RIVET_M, on)
        p.seam((c - f) * chord, on, dirt=0.14)
    for x in WING_JOINTS:
        p.seam(a - x, on, dirt=0.24)
        for d in (-0.02, 0.02):
            p.rivets(a - x + d, s, RIVET_M, on)
    if not top:
        for x0, x1, y0, y1 in ((P.JOINT_X + 0.10, P.JOINT_X + 1.0, P.st(3.95), P.st(4.75)), (P.la(6.1), P.la(6.5), P.st(4.5), P.st(4.9))):  # covers [assumed]
            p.seam(np.maximum(np.abs(a - (x0 + x1) / 2) - (x1 - x0) / 2, np.abs(s - (y0 + y1) / 2) - (y1 - y0) / 2), on, dirt=0.16)
    for x in np.arange(P.AILERON_X[0] + 0.12, P.AILERON_X[1], 0.24):  # fabric of the ailerons [description]
        p.tape(a - x, s, moving, 0.030)
        t = np.clip((a - x) / 0.24, 0, 1)
        p.h -= 0.0018 * 4 * t * (1 - t) * moving
    _wear(p, s - le, 0.35 if top else 0.25, p.seed + 7)
    if top:  # the crew's way up at the root of the wing
        _wear(p, np.abs(a - 0.80) - 0.20, 0.10 * (s > P.WALKWAY[2]) * (s < P.WALKWAY[3]), 38)
    wake = np.exp(-((a - P.NAC_X - (0.25 if top else 0.0)) / 0.55) ** 2) * smooth(0.0, 0.3, c)
    p.streaks_b(0.45 * wake, p.seed + 9, SOOT, 0.7, 1.3, 0.06)
    p.streaks_b((0.10 if top else 0.16) * smooth(0.3, 0.7, c), p.seed + 10, OIL, 0.5, 0.9, 0.05)
    return part, p


def _fuselage(part):
    top, belly, side = part == "fus_top", part == "fus_belly", part in ("fus_fore", "fus_aft")
    p = _coat(part, LIGHT if belly else KHAKI, {"fus_top": 80, "fus_belly": 90, "fus_fore": 70, "fus_aft": 75}[part])
    s, q = p.a, p.b
    if side:
        line = np.interp(s, *zip(*DEMARCATION)) + 0.012 * noise(s, q, 0.5, 5.0, 71)
        p.mix(LIGHT, smooth(0.008, -0.008, q - line))
        _panels(p, s, FUS_JOINTS, q, sorted(FUS_LINES), p.seed + 11)
        for z in np.arange(-0.80, 1.10, 0.15):
            p.rivets(q - z, s, RIVET_M)
        for z in FUS_LINES:
            p.seam(q - z, s > P.NOSE_FRAMES[3], dirt=0.15)
        p.streaks(0.16 * smooth(0.1, -0.7, q) * smooth(3.0, 6.0, s), p.seed + 6, long=1.5)
    else:
        _panels(p, s, FUS_JOINTS, q, (0.2,), p.seed + 11)
        for x in np.arange(0.0, 0.58, 0.12):
            p.rivets(q - x, s, RIVET_M)
    for f in FUS_JOINTS:
        p.seam(s - f, dirt=0.22)
        for d in (-0.02, 0.02):
            p.rivets(s - f + d, q, RIVET_M)
    for f in np.arange(2.1, 12.4, FUS_FRAMES):
        p.rivets(s - f, q, RIVET_M)
    if top:  # aft end of the hump and the edge of the gunner's opening, rubbed by boots and hands
        _wear(p, np.abs(s - (P.PIT[0] + P.PIT[1]) / 2) - 0.25, 0.25, 87)
    if belly:
        p.streaks(0.32 * smooth(3.0, 5.5, s) * np.exp(-np.clip(s - 6, 0, None) / 4), 95, long=1.8)
    return part, p


def _nacelle(part):
    side = part == "nac_side"
    p = _coat(part, LIGHT if part == "nac_belly" else KHAKI, {"nac_side": 110, "nac_top": 120, "nac_belly": 130}[part])
    s, q = p.a, p.b
    c0, c1 = P.COWL
    behind = s > P.COLLAR[1]
    if side:
        p.mix(LIGHT, smooth(0.010, -0.010, q + 0.52 - 0.02 * noise(s, q, 0.5, 5.0, 111)) * behind)
    if part == "nac_belly":  # the cowling is khaki all round
        p.mix(KHAKI, 1.0 * ~behind)
    joints = (P.st(3.53), P.st(4.39), P.st(5.10), P.st(5.75))
    _panels(p, s, [c1, *joints], q, (-0.35, 0.35), p.seed + 11)
    for f in joints:
        p.seam(s - f, dirt=0.22)
        for d in (-0.018, 0.018):
            p.rivets(s - f + d, q, RIVET_M)
    for d in (-0.45, -0.15, 0.15, 0.45):
        p.rivets(q - d, s, RIVET_M, behind)
    p.seam(q, (s > c0 + 0.15) & (s < c1), dirt=0.2)
    back = np.clip(s - c1, 0, None)
    if part == "nac_top":  # the outlet of the exhaust lies outboard above
        soot = np.exp(-((q - 0.55) / (0.10 + 0.05 * back)) ** 2) * smooth(c1 - 0.1, c1 + 0.1, s) * np.exp(-back / 1.6)
        p.mix(SOOT, 0.55 * soot * (0.7 + 0.4 * noise(s, q, 1.0, 0.05, 115, 3)), 0.8)
    amount = 0.24 * smooth(-0.5, -1.0, q) if side else 0.38 if part == "nac_belly" else 0.05
    p.streaks(amount * smooth(c1, c1 + 0.4, s) * np.exp(-back / 2.5), p.seed + 6, long=1.0)
    heat = band(s - c0 - 0.16, 0.05, 0.05)  # paint burnt next to the collector ring
    p.shade(-0.30 * heat)
    return part, p


def _ribs(p, d, pitch, along_, moving):
    p.tape(d, along_, moving, 0.030)
    t = np.clip(d / pitch, 0, 1)
    p.h -= 0.0018 * 4 * t * (1 - t) * moving


def _tail(top):
    part = "tail_top" if top else "tail_bottom"
    p = _coat(part, KHAKI if top else LIGHT, 140 if top else 150)
    a, s = p.a, -p.b
    le = along(a, G.stab_le)
    moving = s > P.STAB_HINGE
    fixed = ~moving & (s > le)
    for x in np.arange(0.30, 3.0, 0.32):
        p.rivets(a - x, s, RIVET_M, fixed)
    for x in np.arange(0.30, 2.9, 0.21):  # fabric-covered elevators [description]
        _ribs(p, a - x, 0.21, s, moving)
    for f in (0.30, 0.72):
        d = s - le - f * (P.STAB_HINGE - le)
        p.rivets(d, a, RIVET_M, fixed)
        p.seam(d - 0.018, fixed, dirt=0.14)
    _wear(p, s - le, 0.25, p.seed + 7)
    return part, p


def _fin(outer):
    part = "fin_out" if outer else "fin_in"
    p = _coat(part, KHAKI, 160 if outer else 170)
    s, z = p.a, p.b
    moving = s > P.RUD_HINGE
    for h in np.arange(0.05, 1.60, 0.26):
        p.rivets(z - h, s, RIVET_M, ~moving)
    for h in np.arange(0.02, 1.60, 0.21):
        _ribs(p, z - h, 0.21, s, moving)
    p.rivets(s - P.st(11.95), z, RIVET_M, ~moving)
    p.seam(s - P.st(11.92), ~moving, dirt=0.14)
    p.streaks(0.08 + 0.0 * s, p.seed + 6, long=0.8)
    return part, p


def build():
    """The three textures by name."""
    return A.assemble([
        _wing(True), _wing(False), _fuselage("fus_fore"), _fuselage("fus_aft"), _fuselage("fus_top"), _fuselage("fus_belly"),
        _nacelle("nac_side"), _nacelle("nac_top"), _nacelle("nac_belly"), _tail(True), _tail(False), _fin(True), _fin(False),
        ("plain", _coat("plain", KHAKI, 190))])


if __name__ == "__main__":  # quick look: python3 skin.py <folder>
    import sys

    preview(build(), sys.argv[1])
