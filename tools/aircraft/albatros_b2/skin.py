"""The skin of albatros_b2: where every covered surface lies in the atlas, and what is painted there.

Each region is a flat projection of a surface, so ribs, tapes and joints are drawn in metres at their
place on the aircraft (lib/skinkit.py). Port and starboard share a region: the camouflage is mirrored,
as it is on the lower wings of the booklet's sheets. Everything is in the authoring datum frame of
geom.py (s = -y, metres aft of the propeller hub).

Taken from the booklet's sheets (GPM, reference/): ribs and the short ribs between them of both wings
(Ark.1 0b979b2d, Ark.4 58cdb865), ribs of the tailplane, elevators, fin and rudder (Ark.5 8d56256d) and the
joints of the fuselage plywood (Ark.2 b524e8a3).
Assumed, as no source shows them (README "Surface"): the sag of the fabric between the ribs, width of the
tapes, pitch of the stitches, the nails along the plywood joints, and all fading, dirt and oil.
"""

import numpy as np

import geom as G
import textures
from lib import texgen as tg
from lib.skinkit import MUD, OIL, SAG_M, SOOT, TAPE_M, Atlas, Paint, along, band, noise, preview, sag, smooth, tiled

# --- structure read off the sheets -------------------------------------------------------------------
UP_RIBS = [0.41 + 0.397 * k for k in range(15)]
LO_RIBS = [0.666 + 0.418 * k for k in range(12)]
UP_SHORT_C, LO_SHORT_C = 1.16, 0.30  # the short ribs reach this far behind the leading edge
STAB_RIBS = (0.42, 0.85, 1.29)
ELEV_RIBS = (0.49, 0.95, 1.62)
FIN_RIBS_S = (6.03, 6.59)
RUDDER_RIBS_Z = (0.26, 0.52, 0.93)
PLY_JOINTS_S = (1.55, 2.98, 3.49, 4.75)

BLUE = np.array((0.62, 0.74, 0.77))
GREY = np.array((0.50, 0.51, 0.50))

A = Atlas(2048, {
    # wings: a = span |x|, b = -distance behind the leading edge
    "up_top": (1.0, 1.0, -0.02, 6.42, -2.02, 0.02),
    "up_bottom": (0.85, 0.85, -0.02, 6.42, -2.02, 0.02),
    "lo_top": (1.0, 1.0, 0.40, 5.62, -1.90, 0.02),
    "lo_bottom": (0.85, 0.85, 0.40, 5.62, -1.90, 0.02),
    # fuselage: a = station, b = height (sides) or x (top, belly)
    "fus_side": (1.15, 1.15, 0.38, 7.06, -0.60, 0.48),
    "fus_top": (0.9, 0.7, 1.10, 7.06, -0.50, 0.50),
    "fus_belly": (1.0, 0.6, 0.90, 7.06, -0.50, 0.50),
    "nose_side": (1.15, 1.15, 0.12, 1.36, -0.52, 0.48),
    "nose_top": (1.0, 1.0, 0.12, 1.36, -0.50, 0.50),
    "nose_belly": (0.8, 0.8, 0.12, 1.06, -0.50, 0.50),
    # tail: a = span |x| or station, b = station or height
    "tail_top": (0.85, 0.85, -0.02, 1.90, -7.58, -4.88),
    "tail_bottom": (0.85, 0.85, -0.02, 1.90, -7.58, -4.88),
    "fin": (0.9, 0.9, 5.20, 7.68, -0.06, 1.28),
    "plain_camo": (0.2, 0.2, 0.0, 1.0, 0.0, 1.0),
    "plain_blue": (0.2, 0.2, 0.0, 1.0, 0.0, 1.0),
    "plain_grey": (0.2, 0.2, 0.0, 1.0, 0.0, 1.0),
})

# painted from the atlas; the markings only take their relief and roughness from it
SKIN_MATERIALS = ("Mat_Camo", "Mat_Under_Blue", "Mat_Metal_Grey")


def project(node, material, normal, centre):
    """The region a face lies in and the map from a datum point to its UV.

    `normal`, `centre`: of the face, datum frame. Whole faces go to one region, so none is torn."""
    n, marked = node, node.endswith("_Markings")
    under = material == "Mat_Under_Blue"
    if n.startswith(("Wing_", "Aileron_")) and "Horn" not in n:
        w = "Lower" if "_Lower" in n else "Upper"
        if marked:
            under = centre[2] < G.chord_line_z(w, centre[0], centre[1])
        r = A[("up_" if w == "Upper" else "lo_") + ("bottom" if under else "top")]
        return lambda p: r.uv(abs(p[0]), p[1] - G.LE_Y)
    if n.startswith(("Stab_H", "Elevator_")) and "Horn" not in n:
        r = A["tail_bottom" if under else "tail_top"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_V", "Rudder")) and n != "Rudder_Horn":
        r = A["fin"]
        return lambda p: r.uv(-p[1], p[2])
    if n == "Fuselage" or n.startswith("Fuselage_Markings"):
        part = "nose_" if material == "Mat_Metal_Grey" else "fus_"
        if under or (not marked and normal[2] < -0.7):
            r = A[part + "belly"]
        elif not marked and normal[2] > 0.7:
            r = A[part + "top"]
        else:
            r = A[part + "side"]
            return lambda p: r.uv(-p[1], p[2])
        return lambda p: r.uv(-p[1], p[0])
    r = A[{"Mat_Camo": "plain_camo", "Mat_Under_Blue": "plain_blue"}.get(material, "plain_grey")]
    c = r.uv(0.5, 0.5)
    return lambda p: c


CAMO = tg.camouflage(1024, textures.CAMO, 14, 3)


def _camouflage(a, b):
    return tiled(CAMO, a, b, 2.5)


def _wing(w, under):
    part = ("up_" if w == "Upper" else "lo_") + ("bottom" if under else "top")
    a, b = A[part].grid()
    c = -b
    seed = {"up_top": 30, "up_bottom": 40, "lo_top": 50, "lo_bottom": 60}[part]
    p = Paint(BLUE if under else _camouflage(a, b), 0.60, 0.0, a, b, seed)
    p.cloth(0.06)
    half = G.WINGS[w]["half"]
    le = along(a, lambda x: G.LE_Y - G.wing_le(w, min(x, half)))
    te = along(a, lambda x: G.LE_Y - G.wing_te(w, min(x, half)))
    ribs = [-UP_RIBS[0], *UP_RIBS, half] if w == "Upper" else [0.25, *LO_RIBS, half]
    short_c = UP_SHORT_C if w == "Upper" else LO_SHORT_C
    split = sorted(ribs + [(x0 + x1) / 2 for x0, x1 in zip(ribs, ribs[1:])])
    front = 1.0 - smooth(short_c * 0.85, short_c * 1.1, c)
    p.covering(a, ribs, c, le, te, 1.0 - front)
    p.h -= SAG_M * front * smooth(0.0, 0.12, c - le) * sag(a, split) / 2
    for x in split[1::2]:
        p.shade(-0.04 * band(a - x, 0.015, 0.02) * front)
    p.tape(te - c - TAPE_M / 2)
    if under:  # light through the doped linen: spars show dark from below
        for f in G.SPAR_C:
            p.shade(-0.07 * band(c - f * G.CHORD, 0.06, 0.05))
        for x in ribs[1:-1]:
            p.shade(-0.07 * band(a - x, 0.018, 0.022))
    if w == "Upper":
        ail = smooth(G.AIL_X0 - 0.01, G.AIL_X0, a)
        for d in (-0.03, 0.03):
            p.tape(c - (G.LE_Y - G.AIL_HINGE_Y) + d, None, ail)
    p.edges(c, le, te, -0.07 if under else 0.06)
    if not under:
        p.mix(MUD, 0.10 * smooth(0.0, 0.8, noise(a, b, 0.7, 0.9, seed + 9, 3)), 0.75)
        if w == "Lower":  # boots at the root
            p.specks(0.35 * smooth(1.2, 0.5, a), seed + 10)
    return part, p


def _fuselage(part):
    s, q = A[part].grid()
    belly, top = part == "fus_belly", part == "fus_top"
    seed = {"fus_side": 70, "fus_top": 80, "fus_belly": 90}[part]
    p = Paint(BLUE if belly else _camouflage(s, q), 0.52, 0.0, s, q, seed)
    p.sheet(0.07, waves=0.0010)  # plywood: smooth, a little wavy between the formers
    for f in PLY_JOINTS_S:
        p.seam(s - f, dirt=0.22)
        for d in (-0.018, 0.018):
            p.rivets(s - f + d, q, 0.05)
    back = np.clip(s - 1.0, 0, None)
    if belly:
        p.streaks(0.65 * np.exp(-back / 1.8) * smooth(0.45, 0.1, np.abs(q)), 95, long=1.0)
        p.specks(0.35 * np.exp(-np.clip(s - 1.8, 0, None) / 2.2), 97)
    elif top:
        p.streaks(0.25 * np.exp(-back / 0.8), 85)
    else:
        zt, zb = along(s, G.fus_zt), along(s, G.fus_zb)
        for line in (zt - 0.02, zb + 0.02):  # nailed along the longerons
            p.rivets(q - line, s, 0.05)
        run = noise(s, q, 0.8, 0.03, 75, 3)
        soot = np.exp(-((q - 0.20) / (0.06 + 0.06 * back)) ** 2) * np.exp(-back / 1.3)
        p.mix(SOOT, 0.35 * soot * (0.7 + 0.5 * run), 0.75)
        p.streaks(0.45 * np.exp(-back / 1.6) * smooth(0.10, -0.40, q), 76)
        p.specks(0.40 * smooth(-0.05, -0.45, q) * np.exp(-np.clip(s - 2.2, 0, None) / 1.8), 77)
    return part, p


def _nose(part):
    s, q = A[part].grid()
    p = Paint(GREY, 0.45, 0.7, s, q, {"nose_side": 110, "nose_top": 120, "nose_belly": 130}[part])
    p.sheet(0.08)
    if part == "nose_side":
        run = noise(s, q, 0.05, 0.5, p.seed + 3, 3)
        p.mix(OIL, 0.45 * smooth(0.30, 0.45, s) * smooth(-0.40, 0.25, q) * smooth(0.1, 0.7, run), 0.3, 0.0)
    p.streaks(0.40 * (smooth(0.0, -0.35, q) if part == "nose_side" else 1.0), p.seed + 4, long=0.5)
    return part, p


def _tail(under):
    part = "tail_bottom" if under else "tail_top"
    a, b = A[part].grid()
    s = -b
    p = Paint(BLUE if under else _camouflage(a, b), 0.60, 0.0, a, b, 150 if under else 140)
    p.cloth(0.07)
    hinge = -G.ELEV_HINGE_Y
    fixed = (s < hinge).astype(float)
    p.covering(a, [0.0, *STAB_RIBS, 1.81], s, 4.90, hinge, fixed)
    p.covering(a, [0.0, *ELEV_RIBS, 1.87], s, hinge, 7.56, 1 - fixed)
    for d in (-0.03, 0.03):
        p.tape(s - hinge + d)
    return part, p


def _fin():
    s, z = A["fin"].grid()
    p = Paint(_camouflage(s, z), 0.60, 0.0, s, z, 160)
    p.cloth(0.07)
    hinge = -G.RUD_HINGE_Y
    fixed = (s < hinge).astype(float)
    p.covering(s, [5.30, *FIN_RIBS_S, hinge], z, 0.10, 1.40, fixed)
    p.covering(z, [-0.03, *RUDDER_RIBS_Z, 1.25], s, hinge, 7.62, 1 - fixed)
    for d in (-0.03, 0.03):
        p.tape(s - hinge + d)
    p.specks(0.25 * smooth(0.3, 0.0, z), 167)
    return "fin", p


def _plain(part, base, metal):
    a, b = A[part].grid()
    return part, Paint(base if base is not None else _camouflage(a, b), 0.55, metal, a, b, 1)


def build():
    """The three textures by name."""
    return A.assemble([
        _wing("Upper", False), _wing("Upper", True), _wing("Lower", False), _wing("Lower", True),
        _fuselage("fus_side"), _fuselage("fus_top"), _fuselage("fus_belly"),
        _nose("nose_side"), _nose("nose_top"), _nose("nose_belly"), _tail(False), _tail(True), _fin(),
        _plain("plain_camo", None, 0.0), _plain("plain_blue", BLUE, 0.0), _plain("plain_grey", GREY, 0.7)])


if __name__ == "__main__":  # quick look: python3 skin.py <folder>
    import sys

    preview(build(), sys.argv[1])
