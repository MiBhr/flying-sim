"""The skin of b25: where every outer surface lies in the atlas, and what is painted there.

Each region is a flat projection of a surface, so frames, stringers, sheet joints and rivets are drawn in
metres at their place on the aircraft (lib/skinkit.py). Port and starboard share a region. Everything is
in the authoring datum frame of geom.py (s = -y, metres aft of the nose glazing).

43-35972 is bare aluminium [photo]. From the plan: the joints of the fuselage sections and the long joints
of its sides, the spars and joints of the wing, the ribs of rudders and elevators. Assumed (README "Surface"):
the pitch of the rivets, the frames and stringers between the joints, the tone of single sheets, oil and soot.
"""

import numpy as np

import geom as G
import geom_body as B
import plan_data as P
from lib.skinkit import OIL, SOOT, Atlas, Paint, along, band, noise, preview, smooth

ALU = np.array((0.735, 0.745, 0.755))
BLUE = np.array((0.055, 0.245, 0.505))
COWL_BLUE = np.array((0.16, 0.56, 0.80))
RIVET_M = 0.045
FUS_JOINTS = (1.88, 3.54, 5.05, 7.63, 9.02, 11.47, 14.60)  # [plan]
FUS_FRAMES = 0.36  # [assumed]
FUS_LINES = (0.62, 0.02, -0.44)  # long joints of the sides [plan]
WING_JOINTS = (3.92, 6.58, 9.66)  # [plan]
WING_SPARS = (0.155, 0.33, 0.673)  # chord fractions [article]
RIB_PITCH = 0.42  # [assumed]
NAC_JOINTS = (4.92, 5.42, 6.35, 7.6, 8.75)

A = Atlas(2048, {
    "wing_top": (1.0, 1.0, 0.58, 10.32, -8.93, -4.80),
    "wing_bottom": (0.8, 0.8, 0.58, 10.32, -8.93, -4.80),
    "fus_fore": (1.0, 1.0, 0.00, 7.65, -0.96, 1.34),
    "fus_aft": (1.0, 1.0, 7.60, 16.32, -0.96, 1.34),
    "fus_top": (0.8, 0.8, 0.00, 16.32, 0.0, 0.76),
    "fus_belly": (0.7, 0.7, 0.00, 16.32, 0.0, 0.76),
    "nac_side": (1.0, 1.0, 3.72, 9.42, -0.92, 0.94),
    "nac_top": (0.8, 0.8, 3.72, 9.42, -0.80, 0.80),
    "nac_belly": (0.8, 0.8, 3.72, 9.42, -0.80, 0.80),
    "tail_top": (0.8, 0.8, -0.02, 3.40, -15.93, -13.40),
    "tail_bottom": (0.7, 0.7, -0.02, 3.40, -15.93, -13.40),
    "fin_out": (1.0, 1.0, 13.93, 15.83, 0.07, 2.62),
    "fin_in": (0.8, 0.8, 13.93, 15.83, 0.07, 2.62),
    "plain": (0.3, 0.3, 0.0, 1.0, 0.0, 1.0),
})

SKIN_MATERIALS = ("Mat_Skin", "Mat_Blue")


def project(node, material, normal, centre):
    """The region a face lies in and the map from a datum point to its UV.

    `normal`, `centre`: of the face, datum frame. Whole faces go to one region, so none is torn."""
    n = node
    if n.startswith(("Wing_", "Aileron_", "Flap_", "Trim_Aileron_")):
        r = A["wing_top" if centre[2] >= G.chord_line_z(centre[0], -centre[1]) else "wing_bottom"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_H", "Elevator_", "Trim_Elevator_")):
        r = A["tail_top" if centre[2] >= P.STAB_Z else "tail_bottom"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_V", "Rudder_", "Trim_Rudder_")):
        r = A["fin_out" if abs(centre[0]) > P.FIN_X else "fin_in"]
        return lambda p: r.uv(-p[1], p[2])
    if n.startswith(("Fuselage", "Bomb_Door_", "Hatch_", "Gear_Door_Nose", "Blisters_", "Waist_", "Tail_", "Nose_Art", "CAF_", "Owner_", "Gun_Def")):
        if abs(normal[2]) > 0.75:
            r = A["fus_top" if normal[2] > 0 else "fus_belly"]
            return lambda p: r.uv(-p[1], abs(p[0]))
        r = A["fus_fore" if -centre[1] < P.BOMB_BAY[1] + 0.03 else "fus_aft"]
        return lambda p: r.uv(-p[1], p[2])
    if n.startswith(("Nacelle_", "Gear_Door_", "Cowl_", "Carb_")):
        if abs(normal[2]) > 0.75:
            r = A["nac_top" if normal[2] > 0 else "nac_belly"]
            return lambda p: r.uv(-p[1], abs(p[0]) - P.NAC_X)
        r = A["nac_side"]
        return lambda p: r.uv(-p[1], p[2])
    c = A["plain"].uv(0.5, 0.5)
    return lambda p: c


def _bare(part, seed):
    """Polished aluminium sheet: even in colour, uneven in its shine."""
    a, b = A[part].grid()
    p = Paint(ALU, 0.42, 0.55, a, b, seed)  # dull metal: a mirror would show only dark sky
    p.sheet(0.018, waves=0.0006)
    p.shade(0.02 * noise(a, b, 1.3, 1.3, seed + 4, 4))
    p.rough += 0.05 * noise(a, b, 0.7, 0.05, seed + 5, 3)
    return p


def _panels(p, x, edges, y, cuts, seed, amount=0.045):
    """Every sheet between joints reflects a little differently."""
    rng = np.random.default_rng(seed)
    i = np.searchsorted(np.array(edges), x)
    j = np.searchsorted(np.array(cuts), y)
    t = rng.uniform(-1, 1, (len(edges) + 1, len(cuts) + 1))
    p.shade(amount * t[i, j])
    p.rough += 0.05 * rng.uniform(-1, 1, t.shape)[i, j]


def _wing(top):
    part = "wing_top" if top else "wing_bottom"
    p = _bare(part, 30 if top else 40)
    a, s = p.a, -p.b
    le, te = along(a, G.wing_le), along(a, G.wing_te)
    c = (s - le) / np.maximum(te - le, 0.1)
    on = smooth(0.0, 0.01, s - le) * smooth(0.0, 0.01, te - s)
    _panels(p, a, [2.3, *WING_JOINTS], c, WING_SPARS, p.seed + 11)
    for x in np.arange(0.9, 9.6, RIB_PITCH):
        p.rivets(a - x, s, RIVET_M, on)
        t = np.clip((a - x) / RIB_PITCH, 0, 1)
        p.h -= 0.0007 * 4 * t * (1 - t) * on
    for f in WING_SPARS:
        for d in (-0.02, 0.02):
            p.rivets((c - f) * (te - le) + d, a, RIVET_M, on)
        p.seam((c - f) * (te - le), on, dirt=0.16)
    for x in WING_JOINTS:
        p.seam(a - x, on, dirt=0.24)
        for d in (-0.02, 0.02):
            p.rivets(a - x + d, s, RIVET_M, on)
    wake = np.exp(-((a - P.NAC_X) / 0.80) ** 2) * smooth(0.0, 0.3, c)
    p.streaks_b(0.35 * wake * (0.5 if top else 1.0), p.seed + 9, SOOT, 0.6, 1.2, 0.06)
    if not top:
        p.streaks_b(0.12 * smooth(0.3, 0.7, c), p.seed + 10, OIL, 0.4, 0.9, 0.05)
    return part, p


def _fuselage(part):
    belly, side = part == "fus_belly", part in ("fus_fore", "fus_aft")
    p = _bare(part, {"fus_top": 80, "fus_belly": 90, "fus_fore": 70, "fus_aft": 75}[part])
    s, q = p.a, p.b
    _panels(p, s, FUS_JOINTS, q, sorted(FUS_LINES) if side else (0.2,), p.seed + 11)
    if side:
        for z in np.arange(-0.85, 1.25, 0.155):
            p.rivets(q - z, s, RIVET_M)
        for z in FUS_LINES:
            p.seam(q - z, dirt=0.18)
        # the scoured, sooty sides behind the propellers and the grime along the keel
        p.shade(-0.06 * smooth(-0.55, -0.85, q))
        p.streaks(0.10 * smooth(0.1, -0.7, q) * smooth(2.0, 5.0, s), p.seed + 6, long=1.5)
    else:
        for x in np.arange(0.0, 0.75, 0.13):
            p.rivets(q - x, s, RIVET_M)
    for f in FUS_JOINTS:
        p.seam(s - f, dirt=0.24)
        for d in (-0.022, 0.022):
            p.rivets(s - f + d, q, RIVET_M)
    for f in np.arange(2.2, 15.8, FUS_FRAMES):
        p.rivets(s - f, q, RIVET_M)
    if part == "fus_top":  # hatch of the life raft [plan]
        frame = np.maximum(np.abs(s - 8.555) - 0.495, q - 0.47)
        p.seam(frame, dirt=0.3)
    if belly:
        p.streaks(0.30 * smooth(2.5, 5.0, s) * np.exp(-np.clip(s - 6, 0, None) / 5), 95, long=1.8)
    return part, p


def _nacelle(part):
    side = part == "nac_side"
    p = _bare(part, {"nac_side": 110, "nac_top": 120, "nac_belly": 130}[part])
    s, q = p.a, p.b
    c0, c1, c2 = P.COWL
    _panels(p, s, [c1, *NAC_JOINTS], q, (-0.35, 0.35), p.seed + 11)
    ring = smooth(0.004, -0.004, s - (c0 + 0.20))  # the blue lip of the cowling [photo]
    p.mix(COWL_BLUE, ring, 0.30, 0.0)
    for f in NAC_JOINTS:
        p.seam(s - f, dirt=0.24)
        for d in (-0.02, 0.02):
            p.rivets(s - f + d, q, RIVET_M)
    p.seam(s - (c0 + 0.47), dirt=0.2)
    for d in (-0.45, -0.15, 0.15, 0.45):
        p.rivets(q - d, s, RIVET_M, s > c2)
    p.seam(q, (s > c0 + 0.20) & (s < c1), dirt=0.2)
    back = np.clip(s - 5.2, 0, None)
    if side:  # exhaust stain behind the outlet; the inner side has none, but shares the picture faintly
        soot = np.exp(-((q - 0.05 + 0.03 * back) / (0.10 + 0.07 * back)) ** 2) * smooth(5.1, 5.4, s) * np.exp(-back / 1.6)
        p.mix(SOOT, 0.45 * soot * (0.7 + 0.4 * noise(s, q, 1.0, 0.05, 115, 3)), 0.7, 0.3)
        p.streaks(0.22 * smooth(0.1, -0.6, q) * smooth(4.6, 5.0, s), 116, long=1.0)
    elif part == "nac_belly":
        p.streaks(0.40 * smooth(4.6, 5.0, s) * np.exp(-back / 2.5), p.seed + 6, long=1.0)
    return part, p


def _fabric(p, d, along_, where):
    """Taped ribs of a fabric-covered control surface in aluminium dope [article: fabric on tail and ailerons assumed]."""
    p.tape(d, along_, where, 0.035)


def _tail(top):
    part = "tail_top" if top else "tail_bottom"
    p = _bare(part, 140 if top else 150)
    a, s = p.a, -p.b
    le = along(a, G.stab_le)
    fixed = (s < P.STAB_HINGE) & (s > le)
    moving = s > P.STAB_HINGE
    for x in np.arange(0.35, 3.3, 0.36):
        p.rivets(a - x, s, RIVET_M, fixed)
    for x in np.arange(0.62, 3.2, 0.235):
        _fabric(p, a - x, s, moving)
        t = np.clip((a - x) / 0.235, 0, 1)
        p.h -= 0.002 * 4 * t * (1 - t) * moving
    p.metal = np.where(moving, 0.25, p.metal)
    p.rough = np.where(moving, p.rough + 0.18, p.rough)
    for f in (0.22, 0.48):
        d = s - le - f * (P.STAB_TE - le)
        p.rivets(d, a, RIVET_M, fixed)
        p.seam(d - 0.02, fixed, dirt=0.16)
    return part, p


def _fin(outer):
    part = "fin_out" if outer else "fin_in"
    p = _bare(part, 160 if outer else 170)
    s, z = p.a, p.b
    moving = (s > P.RUD_HINGE) & (z > P.RUD_Z[0]) & (z < P.RUD_Z[1])
    if outer:
        p.c = np.ones(p.c.shape) * BLUE
        p.shade(0.04 * noise(s, z, 0.5, 0.5, 161, 4))
        p.metal[:] = 0.0
        p.rough[:] = 0.42
    for h in (0.45, 0.80, 1.15, 1.50, 1.85, 2.20):
        p.rivets(z - h, s, RIVET_M, ~moving)
    for h in np.arange(0.40, 2.40, 0.215):
        _fabric(p, z - h, s, moving)
    p.rivets(s - 14.55, z, RIVET_M, ~moving)
    p.seam(s - 14.35, ~moving, dirt=0.14)
    if not outer:
        p.metal = np.where(moving, 0.25, p.metal)
        p.rough = np.where(moving, p.rough + 0.18, p.rough)
    return part, p


def build():
    """The three textures by name."""
    return A.assemble([
        _wing(True), _wing(False), _fuselage("fus_fore"), _fuselage("fus_aft"), _fuselage("fus_top"), _fuselage("fus_belly"),
        _nacelle("nac_side"), _nacelle("nac_top"), _nacelle("nac_belly"), _tail(True), _tail(False), _fin(True), _fin(False),
        ("plain", _bare("plain", 190))])


if __name__ == "__main__":  # quick look: python3 skin.py <folder>
    import sys

    del B
    preview(build(), sys.argv[1])
