"""The skin of pzl_los: where every outer surface lies in the atlas, and what is painted there.

Each region is a flat projection of a surface, so frames, stringers, sheet joints and rivets are drawn in
metres at their place on the aircraft (lib/skinkit.py). Port and starboard share a region. Everything is
in the authoring datum frame of geom.py (s = -y, metres aft of the nose glazing).

Taken from the drawing (Mroczek 1958, reference/three_view_pzl37b_modelarz_1958_mroczek.jpg, 81.9 px/m
along, 78 px/m across the wing panel): the rivet lines of the wing's ribs and spars, the joints of its
sheets, the sheet joints of the fuselage, the spars and ribs of the fins and rudders.
Assumed, as the drawing does not show them or only hints at them (README "Surface"): the pitch of the
rivets, the frames halfway between the fuselage joints and the spacing of its stringers, the rivet lines
of the tailplane and the nacelles, and all fading, dirt, oil, soot and bare metal.
"""

import numpy as np

import geom as G
import textures
from lib import texgen as tg
from lib.skinkit import BARE, MUD, SOOT, Atlas, Paint, along, band, noise, preview, smooth, tiled

# --- structure read off the drawing -----------------------------------------------------------------
RIBS = [0.638 + 0.307 * k for k in range(27)]  # drawn from 2.48 m outwards; the same pitch further in
SPARS_C = (0.13, 0.64, 0.74)  # front, rear, false spar ahead of flap and aileron (chord fractions)
NOSE_JOINTS = (3.12, 4.35, 5.58, 6.79)  # sheet joints ahead of the front spar, span
MID_JOINTS = (3.43, 4.96, 6.83, 8.35)  # between the spars
REAR_JOINTS = (3.43, 4.66, 5.90, 7.27)  # behind the rear spar
FUS_JOINTS = (1.70, 2.83, 3.32, 4.34, 4.92, 6.33, 7.13, 8.14, 9.05, 9.97, 10.80)
FUS_CUT_S = FUS_JOINTS[5]
FUS_LINE_Z = 0.93  # long joint under the cabin windows
FIN_SPARS_S = (11.68, 11.92)
FIN_RIBS_Z = (0.51, 0.81, 1.22, 1.62, 1.88)
# --- assumed -----------------------------------------------------------------------------------------
RIVET_M = 0.040
STRINGERS_ETA = (0.16, 0.26, 0.36, 0.52, 0.62, 0.72, 0.82, 0.90)  # parts of the fuselage height
STAB_RIBS = [0.30 * k for k in range(1, 10)]
STAB_SPAR_C = 0.25
NAC_FRAMES_S = (2.95, 3.45, 3.95, 4.45, 4.95, 5.45)

BLUE = np.array((0.60, 0.68, 0.70))
KHAKI = tg.camouflage(1024, textures.KHAKI, 18, 7)
NAC_SPLIT_Z, COWL_SPLIT_Z = -0.15, -0.20  # khaki above, blue below (geom.py)

A = Atlas(2048, {
    # wing: a = span |x|, b = -station
    "wing_top": (1.0, 1.0, 0.38, 8.99, -6.42, -2.82),
    "wing_bottom": (0.8, 0.8, 0.38, 8.99, -6.42, -2.82),
    # fuselage: a = station, b = height (sides) or x (top, belly)
    # (the sides in two pieces, cut at the sheet joint at FUS_CUT_S: in one they would set the scale)
    "fus_side_fore": (1.0, 1.0, 0.00, 6.55, -0.58, 1.58),
    "fus_side_aft": (1.0, 1.0, 6.10, 12.52, -0.58, 1.58),
    "fus_top": (0.8, 0.8, 1.60, 12.52, -0.55, 0.55),
    "fus_belly": (0.6, 0.6, 0.00, 12.52, -0.55, 0.55),
    # nacelle with its cowling: a = station, b = height or distance from its axis outwards
    "nac_side": (1.0, 1.0, 1.72, 6.34, -0.90, 0.80),
    "nac_top": (0.9, 0.9, 1.72, 6.34, -0.80, 0.80),
    "nac_belly": (0.7, 0.7, 1.72, 6.34, -0.80, 0.80),
    # tail: a = span |x| or station, b = -station or height
    "tail_top": (0.8, 0.8, -0.02, 3.12, -12.88, -10.42),
    "tail_bottom": (0.7, 0.7, -0.02, 3.12, -12.88, -10.42),
    "fin": (1.0, 1.0, 11.10, 12.94, 0.10, 2.21),
    "plain_khaki": (0.3, 0.3, 0.0, 1.0, 0.0, 1.0),
    "plain_blue": (0.3, 0.3, 0.0, 1.0, 0.0, 1.0),
})

# painted from the atlas; the markings only take their relief and roughness from it
SKIN_MATERIALS = ("Mat_Khaki", "Mat_Under_Blue")


def project(node, material, normal, centre):
    """The region a face lies in and the map from a datum point to its UV.

    `normal`, `centre`: of the face, datum frame. Whole faces go to one region, so none is torn."""
    n, marked = node, node.endswith("_Markings")
    blue = material == "Mat_Under_Blue"
    if n.startswith(("Wing_", "Aileron_", "Slat_", "Flap_")):
        if marked:
            blue = centre[2] < G.chord_line_z(centre[0], -centre[1])
        r = A["wing_bottom" if blue else "wing_top"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_H", "Elevator_", "Trim_Elevator_")):
        r = A["tail_bottom" if blue else "tail_top"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_V", "Rudder_")):
        r = A["fin"]
        return lambda p: r.uv(-p[1], p[2])
    if n in ("Fuselage", "Gondola_Blister") or n.startswith("Bomb_Door_"):
        if abs(normal[2]) > 0.75:
            r = A["fus_top" if normal[2] > 0 else "fus_belly"]
            return lambda p: r.uv(-p[1], abs(p[0]))
        r = A["fus_side_fore" if -centre[1] < FUS_CUT_S else "fus_side_aft"]
        return lambda p: r.uv(-p[1], p[2])
    if n.startswith(("Nacelle_", "Gear_Door_", "Cowl_R", "Cowl_L")):
        if abs(normal[2]) > 0.75:
            r = A["nac_top" if normal[2] > 0 else "nac_belly"]
            return lambda p: r.uv(-p[1], abs(p[0]) - G.NAC_X)
        r = A["nac_side"]
        return lambda p: r.uv(-p[1], p[2])
    c = A["plain_blue" if blue else "plain_khaki"].uv(0.5, 0.5)
    return lambda p: c


def _metal(part, blue, seed):
    """Painted sheet: khaki or light blue, faded unevenly."""
    a, b = A[part].grid()
    p = Paint(BLUE if blue else tiled(KHAKI, a, b, 3.0), 0.55, 0.0, a, b, seed)
    p.sheet(0.05, waves=0.0010)
    p.shade(0.05 * noise(a, b, 1.3, 1.3, seed + 4, 4))
    return p


def _wing(blue):
    part = "wing_bottom" if blue else "wing_top"
    p = _metal(part, blue, 40 if blue else 30)
    a, s = p.a, -p.b
    le, te = along(a, G.wing_le), along(a, G.wing_te)
    c = (s - le) / np.maximum(te - le, 0.1)
    on = smooth(0.0, 0.01, s - le) * smooth(0.0, 0.01, te - s)
    aileron = (a > G.AIL_X[0]) & (a < G.AIL_X[1]) & (c > G.AIL_C)
    for x in RIBS:
        p.rivets(a - x, s, RIVET_M, on)
        p.shade(-0.03 * band(a - x, 0.02, 0.05) * on)  # the sheet sinks a little between the ribs
        if G.AIL_X[0] < x < G.AIL_X[1]:  # the ailerons' ribs are drawn as raised, dotted bands
            p.h += 0.0006 * band(a - x, 0.02, 0.02) * aileron
    ends = [*RIBS, G.HALF]
    for x0, x1 in zip(ends, ends[1:]):
        t = np.clip((a - x0) / (x1 - x0), 0, 1)
        p.h -= 0.0012 * 4 * t * (1 - t) * on
    inner = on * (a < MID_JOINTS[-1])  # the tip is one piece
    for f in SPARS_C:
        for d in (-0.02, 0.02):
            p.rivets((c - f) * (te - le) + d, a, RIVET_M, inner)
        p.seam((c - f) * (te - le), inner, dirt=0.18)
    front, rear = c < SPARS_C[0], c > SPARS_C[1]
    for joints, where in ((NOSE_JOINTS, front), (MID_JOINTS, ~front & ~rear), (REAR_JOINTS, rear & (c < SPARS_C[2]))):
        for x in joints:
            p.seam(a - x, on * (where | (x == MID_JOINTS[-1])))
    # paint worn off along the leading edge and by boots at the root
    chips = smooth(0.15, 0.45, noise(a, s, 0.05, 0.03, p.seed + 6, 3))
    p.mix(BARE, 0.40 * chips * smooth(0.08, 0.0, s - le) * on, 0.35, 0.9)
    p.shade((-0.05 if blue else 0.05) * smooth(0.25, 0.0, s - le))
    if not blue:
        p.mix(BARE, 0.16 * chips * smooth(1.2, 0.5, a) * smooth(0.2, 0.4, c), 0.4, 0.5)
        p.mix(MUD, 0.08 * smooth(0.0, 0.8, noise(a, s, 0.7, 0.9, 38, 3)), 0.75)
    # oil and soot of the engines behind the nacelles
    wake = np.exp(-((a - G.NAC_X) / 0.75) ** 2) * smooth(0.0, 0.3, c)
    p.streaks_b(0.45 * wake * (1.0 if blue else 0.5), p.seed + 9, SOOT, 0.7, 1.2, 0.06)
    return part, p


def _paint_line(s):
    return along(s, lambda v: G.fus_zb(v) + G.PAINT_ETA * (G.fus_zt(v) - G.fus_zb(v)))


def _fuselage(part):
    belly, side = part == "fus_belly", part.startswith("fus_side")
    p = _metal(part, belly, {"fus_top": 80, "fus_belly": 90}.get(part, 70))
    s, q = p.a, p.b
    if side:
        line = _paint_line(s)
        blue = Paint(BLUE, 0.55, 0.0, s, q, 90)
        blue.shade(0.05 * noise(s, q, 0.6, 0.6, 92, 4))
        p.mix(blue.c, smooth(0.006, -0.006, q - line))
        zb, zt = along(s, G.fus_zb), along(s, G.fus_zt)
        for eta in STRINGERS_ETA:
            p.rivets(q - (zb + eta * (zt - zb)), s, RIVET_M)
        p.seam((q - FUS_LINE_Z), smooth(2.8, 2.83, s) * smooth(10.0, 9.97, s))
    else:
        for d in np.arange(-0.44, 0.45, 0.11):
            p.rivets(q - d, s, RIVET_M)
    joints = [0.0, *FUS_JOINTS, G.FUS_S1]
    for f in FUS_JOINTS:
        p.seam(s - f)
        for d in (-0.02, 0.02):
            p.rivets(s - f + d, q, RIVET_M)
    for f0, f1 in zip(joints, joints[1:]):
        p.rivets(s - (f0 + f1) / 2, q, RIVET_M)
        t = np.clip((s - f0) / (f1 - f0), 0, 1)
        p.h -= 0.0012 * np.abs(np.sin(2 * np.pi * t))
    if belly:
        p.streaks(0.40 * smooth(2.5, 4.5, s) * np.exp(-np.clip(s - 5, 0, None) / 4), 95, long=1.5)
        p.specks(0.30 * smooth(8.0, 11.5, s), 97)
    elif side:
        p.shade(-0.08 * smooth(0.10, 0.0, q - along(s, G.fus_zb)))
        p.streaks(0.18 * smooth(0.3, -0.3, q), 76, long=1.5)
        run = noise(s, q, 0.05, 0.6, 79, 3)  # rain carries dirt down from the joints
        p.shade(-0.07 * smooth(0.1, 0.7, run))
    return part, p


def _nacelle(part):
    side, belly = part == "nac_side", part == "nac_belly"
    p = _metal(part, belly, {"nac_side": 110, "nac_top": 120, "nac_belly": 130}[part])
    s, q = p.a, p.b
    cowl = s < G.COWL_S[1]
    if side:
        split = np.where(cowl, COWL_SPLIT_Z, NAC_SPLIT_Z)
        p.mix(BLUE * (1 + 0.04 * noise(s, q, 0.6, 0.6, 118, 3))[..., None], smooth(0.006, -0.006, q - split))
    for f in NAC_FRAMES_S:
        p.rivets(s - f, q, RIVET_M)
    for f in NAC_FRAMES_S[1::2]:
        p.seam(s - f - 0.02)
    p.seam(s - (G.COWL_S[0] + 0.30), dirt=0.2)  # nose ring of the cowling
    for d in (-0.45, 0.0, 0.45):
        p.rivets(q - d, s, RIVET_M, ~cowl)
    back = np.clip(s - 2.6, 0, None)
    if side:
        soot = np.exp(-((q + 0.50) / (0.10 + 0.05 * back)) ** 2) * smooth(3.2, 3.5, s) * np.exp(-back / 2.5)
        p.mix(SOOT, 0.8 * soot * (0.7 + 0.4 * noise(s, q, 1.0, 0.05, 115, 3)), 0.8)
        p.streaks(0.40 * smooth(0.1, -0.6, q) * smooth(2.3, 2.7, s), 116, long=1.0)
    else:
        p.streaks((0.55 if belly else 0.25) * smooth(2.3, 2.7, s) * np.exp(-back / 2.5), p.seed + 6, long=1.0)
    chips = smooth(0.2, 0.5, noise(s, q, 0.04, 0.04, p.seed + 7, 3))
    p.mix(BARE, 0.5 * chips * smooth(1.86, 1.74, s), 0.35, 0.9)
    return part, p


def _tail(blue):
    part = "tail_bottom" if blue else "tail_top"
    p = _metal(part, blue, 150 if blue else 140)
    a, s = p.a, -p.b
    le = along(a, G.stab_le)
    on = smooth(0.0, 0.01, s - le)
    for x in STAB_RIBS:
        p.rivets(a - x, s, RIVET_M, on)
    spar = s - le - STAB_SPAR_C * (G.STAB_TE - le)
    for d in (-0.02, 0.02):
        p.rivets(spar + d, a, RIVET_M, on)
    p.seam(spar, on, dirt=0.18)
    p.rivets(s - G.ELEV_HINGE_S + 0.05, a, RIVET_M)
    p.rivets(s - G.ELEV_HINGE_S - 0.05, a, RIVET_M)
    chips = smooth(0.2, 0.5, noise(a, s, 0.05, 0.03, p.seed + 6, 3))
    p.mix(BARE, 0.4 * chips * smooth(0.06, 0.0, s - le) * on, 0.35, 0.9)
    return part, p


def _fin():
    p = _metal("fin", False, 160)
    s, z = p.a, p.b
    for f in FIN_SPARS_S:
        p.rivets(s - f, z, RIVET_M)
    for h in FIN_RIBS_Z:
        p.rivets(z - h, s, RIVET_M)
    p.seam(s - FIN_SPARS_S[1] - 0.03, dirt=0.18)
    p.shade(-0.08 * smooth(0.5, 0.1, z))
    return "fin", p


def _plain(part, blue):
    return part, _metal(part, blue, 170)


def build():
    """The three textures by name."""
    return A.assemble([
        _wing(False), _wing(True), _fuselage("fus_side_fore"), _fuselage("fus_side_aft"), _fuselage("fus_top"), _fuselage("fus_belly"),
        _nacelle("nac_side"), _nacelle("nac_top"), _nacelle("nac_belly"), _tail(False), _tail(True), _fin(),
        _plain("plain_khaki", False), _plain("plain_blue", True)])


if __name__ == "__main__":  # quick look: python3 skin.py <folder>
    import sys

    preview(build(), sys.argv[1])
